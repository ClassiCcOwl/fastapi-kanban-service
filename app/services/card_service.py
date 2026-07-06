import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied, ValidationError
from app.models.card import Card, PriorityEnum
from app.models.user import User
from app.repositories.board_repo import BoardRepository
from app.repositories.card_assignment_repo import CardAssignmentRepository
from app.repositories.card_repo import CardRepository
from app.repositories.checklist_repo import ChecklistRepository
from app.repositories.column_repo import ColumnRepository
from app.repositories.label_repo import LabelRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository
from app.repositories.user_repo import UserRepository
from app.services.activity_service import ActivityService
from app.services.comment_service import CommentService
from app.tasks.email_tasks import send_card_assignment_email
from app.utils.ordering import get_next_position, get_position_between
from app.websockets.manager import manager


class CardService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.card_repo = CardRepository(session)
        self.column_repo = ColumnRepository(session)
        self.board_repo = BoardRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.user_repo = UserRepository(session)
        self.label_repo = LabelRepository(session)
        self.checklist_repo = ChecklistRepository(session)
        self.activity_service = ActivityService(session)
        self.comment_service = CommentService(session)
        self.card_assignment_repo = CardAssignmentRepository(session)
        self.project_repo = ProjectRepository(session)

    async def _check_card_permission(self, card: Card, user: User) -> bool:
        """Check if user has permission to modify this card"""
        column = await self.column_repo.get(card.column_id)
        if not column:
            return False
        board = await self.board_repo.get(column.board_id)
        if not board:
            return False
        project = await self.project_repo.get(board.project_id)
        if not project:
            return False
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        return member is not None

    async def create_card(
        self, column_id: uuid.UUID, title: str, user: User, **kwargs
    ) -> dict:
        column = await self.column_repo.get(column_id)
        if not column:
            raise NotFoundException("Column not found")

        # Check permissions
        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")
        project = await self.project_repo.get(board.project_id)
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        # Get existing cards to determine position
        existing_cards = await self.card_repo.get_by_column(column_id)
        position = get_next_position([c.position for c in existing_cards])

        # Handle priority if provided
        if "priority" in kwargs:
            try:
                kwargs["priority"] = PriorityEnum(kwargs["priority"])
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid priority. Must be one of: low, medium, high",
                )

        card = await self.card_repo.create(
            column_id=column_id, title=title, position=position, **kwargs
        )

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="card_created",
            details=f"Card '{card.title}' created in column '{column.name}'",
            card_id=card.id,
        )
        event = {
            "type": "card_created",
            "data": {"card": card},
        }
        await manager.broadcast(board.id, event)
        return {
            "id": card.id,
            "title": card.title,
            "description": card.description,
            "position": card.position,
            "column_id": card.column_id,
            "priority": card.priority.value if card.priority else None,
            "due_date": card.due_date,
            "created_at": card.created_at,
            "updated_at": card.updated_at,
            "deleted_at": card.deleted_at,
        }

    async def get_card(self, card_id: uuid.UUID, user: User) -> dict:
        card = await self.card_repo.get_full_card(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to view this card")

        return await self._serialize_full_card(card)

    async def update_card(self, card_id: uuid.UUID, user: User, **kwargs) -> dict:
        before_update_card = await self.card_repo.get(card_id)
        if not before_update_card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(before_update_card, user):
            raise PermissionDenied("You don't have permission to update this card")

        # Handle priority
        if "priority" in kwargs:
            try:
                kwargs["priority"] = PriorityEnum(kwargs["priority"])
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid priority. Must be one of: low, medium, high",
                )
        card = await self.card_repo.update(card_id, **kwargs)
        column = await self.column_repo.get(card.column_id)
        board = await self.board_repo.get(column.board_id)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="card_updated",
            details=f"Card '{card.title}' updated",
            card_id=card.id,
        )
        event = {
            "type": "card_update",
            "data": {
                "card_before_update": before_update_card,
                "card_after_update": card,
            },
        }
        await manager.broadcast(board.id, event)

        return {
            "id": card.id,
            "title": card.title,
            "description": card.description,
            "position": card.position,
            "column_id": card.column_id,
            "priority": card.priority.value if card.priority else None,
            "due_date": card.due_date,
            "created_at": card.created_at,
            "updated_at": card.updated_at,
            "deleted_at": card.deleted_at,
        }

    async def move_card_by_index(
        self,
        card_id: uuid.UUID,
        new_column_id: uuid.UUID,
        new_index: int,
        user: User,
    ) -> dict:
        """
        Move a card to a new column and position by index.

        Args:
            card_id: The card to move
            new_column_id: The target column ID
            new_index: 0-based index in the target column
            user: The user performing the move
        """
        # 1. Get the card
        before_update_card = await self.card_repo.get(card_id)
        if not before_update_card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(before_update_card, user):
            raise PermissionDenied("You don't have permission to move this card")

        # 2. Get target column
        new_column = await self.column_repo.get(new_column_id)
        if not new_column:
            raise NotFoundException("Target column not found")

        # Check permission on target column
        if not await self._check_column_permission(new_column, user):
            raise PermissionDenied(
                "You don't have permission to move cards to this column"
            )

        # 3. Get all cards in target column (excluding the card being moved)
        all_cards = await self.card_repo.get_by_column(new_column_id)
        all_cards = [c for c in all_cards if c.id != card_id]
        all_cards.sort(key=lambda c: c.position)

        # 4. Validate index
        if new_index < 0 or new_index > len(all_cards):
            raise ValidationError(
                f"Invalid index. Must be between 0 and {len(all_cards)}"
            )

        # 5. Calculate new position using fractional-indexing
        if new_index == 0:
            # Move to beginning
            first_card = all_cards[0] if all_cards else None
            if first_card:
                new_position = get_position_between(None, first_card.position)
            else:
                new_position = get_position_between(None, None)
        elif new_index == len(all_cards):
            # Move to end
            last_card = all_cards[-1] if all_cards else None
            if last_card:
                new_position = get_position_between(last_card.position, None)
            else:
                new_position = get_position_between(None, None)
        else:
            # Move between two cards
            prev_card = all_cards[new_index - 1]
            next_card = all_cards[new_index]
            new_position = get_position_between(prev_card.position, next_card.position)

        # 6. Update the card
        update_data = {"position": new_position}
        if before_update_card.column_id != new_column_id:
            update_data["column_id"] = new_column_id

        card = await self.card_repo.update(card_id, **update_data)

        # 7. Get board for activity logging
        column = await self.column_repo.get(card.column_id)
        board = await self.board_repo.get(column.board_id)

        # 8. Log activity
        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="card_moved",
            details=f"Card '{card.title}' moved to column '{new_column.name}' at index {new_index}",
            card_id=card.id,
        )

        event = {
            "type": "card_update",
            "data": {
                "card_before_update": before_update_card,
                "card_after_update": card,
            },
        }
        await manager.broadcast(board.id, event)

        return {
            "id": card.id,
            "title": card.title,
            "description": card.description,
            "position": card.position,
            "column_id": card.column_id,
            "priority": card.priority.value if card.priority else None,
            "due_date": card.due_date,
            "created_at": card.created_at,
            "updated_at": card.updated_at,
            "deleted_at": card.deleted_at,
        }

    async def _check_column_permission(self, column, user: User) -> bool:
        """Check if user has permission to move cards to this column."""
        board = await self.board_repo.get(column.board_id)
        if not board:
            return False
        project = await self.project_repo.get(board.project_id)
        if not project:
            return False

        # Check if user is a member of the organization
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        return member is not None

    async def delete_card(
        self, card_id: uuid.UUID, user: User, permanent: bool = False
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to delete this card")

        column = await self.column_repo.get(card.column_id)
        board = await self.board_repo.get(column.board_id)

        if permanent:
            await self.card_repo.delete(card_id)
        else:
            await self.card_repo.soft_delete(card_id)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="card_deleted",
            details=f"Card '{card.title}' deleted",
            card_id=card.id,
        )
        event = {"type": "card_deleted", "data": {"deleted_card": card}}
        await manager.broadcast(board.id, event)

        return {"message": "Card deleted successfully"}

    async def restore_card(self, card_id: uuid.UUID, user: User) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to restore this card")

        await self.card_repo.restore(card_id)

        return {"message": "Card restored successfully"}

    async def get_column_cards(
        self, column_id: uuid.UUID, user: User, include_deleted: bool = False
    ) -> list[dict]:
        column = await self.column_repo.get(column_id)
        if not column:
            raise NotFoundException("Column not found")

        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")

        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        cards = await self.card_repo.get_by_column(column_id, include_deleted)
        return [await self._serialize_card(card) for card in cards]

    async def get_card_assignments(self, card_id: uuid.UUID, user: User) -> list[dict]:
        card = await self.card_repo.get_with_assignments(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to view this card")

        assignments = []
        for assignment in card.assignments:
            assignments.append(
                {
                    "card_id": assignment.card_id,
                    "user_id": assignment.user_id,
                    "user_username": assignment.user.username,
                    "user_email": assignment.user.email,
                }
            )
        return assignments

    async def add_label(
        self, card_id: uuid.UUID, name: str, color: str, user: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to edit this card")

        existing = await self.label_repo.get_by_name(card_id, name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Label already exists on this card",
            )

        label = await self.label_repo.create(name=name, color=color, card_id=card_id)
        return {
            "id": label.id,
            "name": label.name,
            "color": label.color,
            "card_id": label.card_id,
            "created_at": label.created_at,
            "updated_at": label.updated_at,
        }

    async def remove_label(
        self, card_id: uuid.UUID, label_id: uuid.UUID, user: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to edit this card")

        label = await self.label_repo.get(label_id)
        if not label or label.card_id != card_id:
            raise NotFoundException("Label not found")

        await self.label_repo.delete(label_id)
        return {"message": "Label removed successfully"}

    async def add_checklist_item(
        self, card_id: uuid.UUID, text: str, user: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to edit this card")

        item = await self.checklist_repo.create(text=text, card_id=card_id)
        return {
            "id": item.id,
            "text": item.text,
            "checked": item.checked,
            "card_id": item.card_id,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
        }

    async def update_checklist_item(
        self,
        card_id: uuid.UUID,
        item_id: uuid.UUID,
        text: str,
        checked: bool,
        user: User,
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to edit this card")

        item = await self.checklist_repo.get(item_id)
        if not item or item.card_id != card_id:
            raise NotFoundException("Checklist item not found")

        update_data = {}
        if text is not None:
            update_data["text"] = text
        if checked is not None:
            update_data["checked"] = checked
        item = await self.checklist_repo.update(item_id, **update_data)
        return {
            "id": item.id,
            "text": item.text,
            "checked": item.checked,
            "card_id": item.card_id,
            "created_at": item.created_at,
            "updated_at": item.updated_at,
        }

    async def delete_checklist_item(
        self, card_id: uuid.UUID, item_id: uuid.UUID, user: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied("You don't have permission to edit this card")

        item = await self.checklist_repo.get(item_id)
        if not item or item.card_id != card_id:
            raise NotFoundException("Checklist item not found")

        await self.checklist_repo.delete(item_id)
        return {"message": "Checklist item deleted successfully"}

    async def assign_user(
        self, card_id: uuid.UUID, user_id: uuid.UUID, assigner: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, assigner):
            raise PermissionDenied(
                "You don't have permission to assign users to this card"
            )

        # Check if already assigned

        existing = await self.card_assignment_repo.is_user_assigned(card_id, user_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already assigned to this card",
            )

        # Add assignment
        await self.card_assignment_repo.create_assignment(card_id, user_id)

        # Send email notification
        assignee = await self.user_repo.get(user_id)
        if assignee:
            send_card_assignment_email.delay(
                to_email=assignee.email,
                card_title=card.title,
                assigned_by=assigner.full_name or assigner.username,
            )

        column = await self.column_repo.get(card.column_id)
        board = await self.board_repo.get(column.board_id)

        await self.activity_service.log_activity(
            user_id=assigner.id,
            board_id=board.id,
            action="card_assigned",
            details=f"User {assignee.username if assignee else 'unknown'} assigned to card '{card.title}'",
            card_id=card.id,
        )
        event = {
            "type": "card_assigned",
            "data": {"card": card, "assignee": assignee},
        }
        await manager.broadcast(board.id, event)

        return {"message": "User assigned successfully"}

    async def unassign_user(
        self, card_id: uuid.UUID, user_id: uuid.UUID, user: User
    ) -> dict:
        card = await self.card_repo.get(card_id)
        if not card:
            raise NotFoundException("Card not found")

        if not await self._check_card_permission(card, user):
            raise PermissionDenied(
                "You don't have permission to unassign users from this card"
            )

        # Remove assignment
        deleted = await self.card_assignment_repo.delete_assignment(card_id, user_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is not assigned to this card",
            )

        column = await self.column_repo.get(card.column_id)
        board = await self.board_repo.get(column.board_id)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="card_unassigned",
            details=f"User {user_id} unassigned from card '{card.title}'",
            card_id=card.id,
        )

        event = {
            "type": "card_unassigned",
            "data": {"card": card, "user_id": user_id},
        }
        await manager.broadcast(board.id, event)

        return {"message": "User unassigned successfully"}

    async def _serialize_card(self, card: Card) -> dict:
        return {
            "id": card.id,
            "title": card.title,
            "description": card.description,
            "position": card.position,
            "column_id": card.column_id,
            "priority": card.priority.value if card.priority else None,
            "due_date": card.due_date,
            "created_at": card.created_at,
            "updated_at": card.updated_at,
            "deleted_at": card.deleted_at,
            "assignee_count": len(card.assignments)
            if hasattr(card, "assignments")
            else 0,
            "comment_count": len(card.comments) if hasattr(card, "comments") else 0,
            "checklist_count": len(card.checklist_items)
            if hasattr(card, "checklist_items")
            else 0,
        }

    async def _serialize_full_card(self, card: Card) -> dict:
        result = await self._serialize_card(card)
        result.update(
            {
                "assignees": [
                    {
                        "id": a.user_id,
                        "username": a.user.username if hasattr(a, "user") else None,
                    }
                    for a in card.assignments
                ]
                if hasattr(card, "assignments")
                else [],
                "comments": [
                    {
                        "id": c.id,
                        "text": c.text,
                        "author_id": c.author_id,
                        "author_username": c.author.username
                        if hasattr(c, "author")
                        else None,
                        "created_at": c.created_at.isoformat()
                        if c.created_at
                        else None,
                    }
                    for c in card.comments
                ]
                if hasattr(card, "comments")
                else [],
                "labels": [
                    {"id": label.id, "name": label.name, "color": label.color}
                    for label in card.labels
                ]
                if hasattr(card, "labels")
                else [],
                "checklist_items": [
                    {"id": ci.id, "text": ci.text, "checked": ci.checked}
                    for ci in card.checklist_items
                ]
                if hasattr(card, "checklist_items")
                else [],
            }
        )
        return result
