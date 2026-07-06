import uuid
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.organization import RoleEnum
from app.models.user import User
from app.repositories.board_repo import BoardRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository
from app.services.activity_service import ActivityService


class BoardService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.board_repo = BoardRepository(session)
        self.project_repo = ProjectRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.activity_service = ActivityService(session)

    async def create_board(self, project_id: uuid.UUID, name: str, user: User) -> dict:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check membership
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        # Create board
        board = await self.board_repo.create(name=name, project_id=project_id)

        # Log activity
        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="board_created",
            details=f"Board '{board.name}' created",
        )

        return {
            "id": board.id,
            "name": board.name,
            "project_id": board.project_id,
            "created_at": board.created_at,
            "updated_at": board.updated_at,
            "deleted_at": board.deleted_at,
        }

    async def get_board(self, board_id: uuid.UUID, user: User) -> dict:
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Check membership via project
        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        return {
            "id": board.id,
            "name": board.name,
            "project_id": board.project_id,
            "created_at": board.created_at,
            "updated_at": board.updated_at,
            "deleted_at": board.deleted_at,
        }

    async def get_project_boards(
        self, project_id: uuid.UUID, user: User, include_deleted: bool = False
    ) -> List[dict]:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check membership
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        boards = await self.board_repo.get_by_project(project_id, include_deleted)

        return [
            {
                "id": b.id,
                "name": b.name,
                "project_id": b.project_id,
                "created_at": b.created_at,
                "updated_at": b.updated_at,
                "deleted_at": b.deleted_at,
            }
            for b in boards
        ]

    async def update_board(self, board_id: uuid.UUID, name: str, user: User) -> dict:
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Check permissions via project
        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to update this board")

        board = await self.board_repo.update(board_id, name=name)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board_id,
            action="board_updated",
            details=f"Board updated to '{name}'",
        )

        return {
            "id": board.id,
            "name": board.name,
            "project_id": board.project_id,
            "updated_at": board.updated_at,
            "created_at": board.created_at,
            "deleted_at": board.deleted_at,
        }

    async def delete_board(
        self, board_id: uuid.UUID, user: User, permanent: bool = False
    ) -> dict:
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Check permissions via project
        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to delete this board")

        if permanent:
            await self.board_repo.delete(board_id)
        else:
            await self.board_repo.soft_delete(board_id)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board_id,
            action="board_deleted",
            details=f"Board '{board.name}' deleted",
        )

        return {"message": "Board deleted successfully"}

    async def restore_board(self, board_id: uuid.UUID, user: User) -> dict:
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Check permissions via project
        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to restore this board")

        await self.board_repo.restore(board_id)

        return {"message": "Board restored successfully"}

    async def get_full_board(self, board_id: uuid.UUID, user: User) -> dict:
        board = await self.board_repo.get_full_board(board_id)
        if not board:
            raise NotFoundException("Board not found")

        # Check membership
        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        return {
            "id": board.id,
            "name": board.name,
            "project_id": board.project_id,
            "columns": [
                {
                    "id": col.id,
                    "name": col.name,
                    "position": col.position,
                    "cards": [
                        {
                            "id": card.id,
                            "title": card.title,
                            "position": card.position,
                            "priority": card.priority.value,
                            "due_date": card.due_date.isoformat()
                            if card.due_date
                            else None,
                        }
                        for card in col.cards
                    ],
                }
                for col in board.columns
            ],
            "created_at": board.created_at,
            "updated_at": board.updated_at,
        }
