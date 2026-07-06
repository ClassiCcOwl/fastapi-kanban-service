import re
import uuid
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.user import User
from app.repositories.board_repo import BoardRepository
from app.repositories.card_repo import CardRepository
from app.repositories.column_repo import ColumnRepository
from app.repositories.comment_repo import CommentRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository
from app.services.activity_service import ActivityService
from app.tasks.email_tasks import send_mention_notification
from app.websockets.manager import manager


class CommentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.comment_repo = CommentRepository(session)
        self.card_repo = CardRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.board_repo = BoardRepository(session)
        self.column_repo = ColumnRepository(session)
        self.project_repo = ProjectRepository(session)
        self.activity_service = ActivityService(session)

    async def create_comment(self, card_id: uuid.UUID, text: str, user: User) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        # Check permissions
        column = await self.column_repo.get(card.column_id)
        if not column:
            raise NotFoundException("Column not found")
        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")
        project = await self.project_repo.get(board.project_id)
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        # Create comment
        comment = await self.comment_repo.create(
            text=text, author_id=user.id, card_id=card_id
        )

        # Parse @mentions
        mentioned_users = await self._parse_mentions(text)
        if mentioned_users:
            for mentioned_user in mentioned_users:
                if mentioned_user.id != user.id:  # Don't notify yourself
                    send_mention_notification.delay(
                        to_email=mentioned_user.email,
                        card_title=card.title,
                        mentioned_by=user.full_name or user.username,
                        comment_text=text,
                    )

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="comment_added",
            details=f"Comment added to card '{card.title}'",
            card_id=card.id,
        )
        event = {
            "type": "comment_created",
            "data": {
                "id": comment.id,
                "text": comment.text,
                "author_id": comment.author_id,
                "author_username": user.username,
                "created_at": comment.created_at,
            },
        }

        await manager.broadcast(board.id, event)

        return {
            "id": comment.id,
            "text": comment.text,
            "author_id": comment.author_id,
            "author_username": user.username,
            "author_email": user.email,
            "card_id": comment.card_id,
            "created_at": comment.created_at,
            "updated_at": comment.updated_at,
            "deleted_at": comment.deleted_at,
        }

    async def get_card_comments(
        self, card_id: uuid.UUID, user: User, include_deleted: bool = False
    ) -> List[dict]:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        # Check permissions
        column = await self.column_repo.get(card.column_id)
        if not column:
            raise NotFoundException("Column not found")
        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")
        project = await self.project_repo.get(board.project_id)
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        comments = await self.comment_repo.get_by_card(card_id, include_deleted)

        return [
            {
                "id": comment.id,
                "text": comment.text,
                "author_id": comment.author_id,
                "author_username": comment.author.username,
                "author_email": comment.author.email,
                "card_id": comment.card_id,
                "created_at": comment.created_at,
                "updated_at": comment.updated_at,
                "deleted_at": comment.deleted_at,
            }
            for comment in comments
        ]

    async def get_comment(self, comment_id: uuid.UUID, user: User) -> dict:
        comment = await self.comment_repo.get_with_author(comment_id)
        if not comment:
            raise NotFoundException("Comment not found")

        card = await self.card_repo.get(comment.card_id)
        if not card:
            raise NotFoundException("Card not found")

        column = await self.column_repo.get(card.column_id)
        if not column:
            raise NotFoundException("Column not found")

        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")

        project = await self.project_repo.get(board.project_id)
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        return {
            "id": comment.id,
            "text": comment.text,
            "author_id": comment.author_id,
            "author_username": comment.author.username,
            "author_email": comment.author.email,
            "card_id": comment.card_id,
            "created_at": comment.created_at,
            "updated_at": comment.updated_at,
            "deleted_at": comment.deleted_at,
        }

    async def update_comment(
        self, comment_id: uuid.UUID, text: str, user: User
    ) -> dict:
        comment = await self.comment_repo.get_with_author(comment_id)
        if not comment:
            raise NotFoundException("Comment not found")

        # Only author can update
        if comment.author_id != user.id:
            raise PermissionDenied("Only the author can update this comment")

        comment = await self.comment_repo.update(comment_id, text=text)

        # Parse new @mentions
        mentioned_users = await self._parse_mentions(text)
        if mentioned_users:
            # Get card and board for notification
            card = await self.card_repo.get(comment.card_id)
            if card:
                for mentioned_user in mentioned_users:
                    if mentioned_user.id != user.id:
                        send_mention_notification.delay(
                            to_email=mentioned_user.email,
                            card_title=card.title,
                            mentioned_by=user.full_name or user.username,
                            comment_text=text,
                        )

        return {
            "id": comment.id,
            "text": comment.text,
            "author_id": comment.author_id,
            "author_username": comment.author.username,
            "author_email": comment.author.email,
            "card_id": comment.card_id,
            "created_at": comment.created_at,
            "updated_at": comment.updated_at,
            "deleted_at": comment.deleted_at,
        }

    async def delete_comment(
        self, comment_id: uuid.UUID, user: User, permanent: bool = False
    ) -> dict:
        comment = await self.comment_repo.get(comment_id)
        if not comment:
            raise NotFoundException("Comment not found")

        # Only author can delete
        if comment.author_id != user.id:
            raise PermissionDenied("Only the author can delete this comment")

        if permanent:
            await self.comment_repo.delete(comment_id)
        else:
            await self.comment_repo.soft_delete(comment_id)

        return {"message": "Comment deleted successfully"}

    async def restore_comment(self, comment_id: uuid.UUID, user: User) -> dict:
        comment = await self.comment_repo.get(comment_id)
        if not comment:
            raise NotFoundException("Comment not found")

        if comment.author_id != user.id:
            raise PermissionDenied("Only the author can restore this comment")

        await self.comment_repo.restore(comment_id)
        return {"message": "Comment restored successfully"}

    async def _parse_mentions(self, text: str) -> List[User]:
        """Parse @mentions from text and return list of User objects"""
        pattern = r"@(\w+)"
        matches = re.findall(pattern, text)

        if not matches:
            return []

        from app.repositories.user_repo import UserRepository

        user_repo = UserRepository(self.session)

        users = []
        for username in set(matches):  # Remove duplicates
            user = await user_repo.get_by_username(username)
            if user:
                users.append(user)

        return users
