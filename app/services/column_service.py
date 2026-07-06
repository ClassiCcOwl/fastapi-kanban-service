import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied, ValidationError
from app.models.organization import RoleEnum
from app.models.user import User
from app.repositories.board_repo import BoardRepository
from app.repositories.column_repo import ColumnRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository
from app.services.activity_service import ActivityService
from app.utils.ordering import get_next_position, get_position_between


class ColumnService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.column_repo = ColumnRepository(session)
        self.board_repo = BoardRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.project_repo = ProjectRepository(session)
        self.activity_service = ActivityService(session)

    async def create_column(self, board_id: uuid.UUID, name: str, user: User) -> dict:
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

        # Get existing columns to determine position
        existing_columns = await self.column_repo.get_by_board(board_id)
        position = get_next_position([c.position for c in existing_columns])

        column = await self.column_repo.create(
            name=name, board_id=board_id, position=position
        )

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board_id,
            action="column_created",
            details=f"Column '{column.name}' created",
        )

        return {
            "id": column.id,
            "name": column.name,
            "position": column.position,
            "board_id": column.board_id,
            "created_at": column.created_at,
            "updated_at": column.updated_at,
            "deleted_at": column.deleted_at,
        }

    async def get_column(self, column_id: uuid.UUID, user: User) -> dict:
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

        return {
            "id": column.id,
            "name": column.name,
            "position": column.position,
            "board_id": column.board_id,
            "created_at": column.created_at,
            "updated_at": column.updated_at,
            "deleted_at": column.deleted_at,
        }

    async def get_board_columns(
        self, board_id: uuid.UUID, user: User, include_deleted: bool = False
    ) -> list[dict]:
        board = await self.board_repo.get(board_id)
        if not board:
            raise NotFoundException("Board not found")

        project = await self.project_repo.get(board.project_id)
        if not project:
            raise NotFoundException("Project not found")

        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        columns = await self.column_repo.get_by_board(board_id, include_deleted)
        return [
            {
                "id": column.id,
                "name": column.name,
                "position": column.position,
                "board_id": column.board_id,
                "created_at": column.created_at,
                "updated_at": column.updated_at,
                "deleted_at": column.deleted_at,
            }
            for column in columns
        ]

    async def update_column(self, column_id: uuid.UUID, name: str, user: User) -> dict:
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

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to update this column")

        column = await self.column_repo.update(column_id, name=name)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="column_updated",
            details=f"Column updated to '{name}'",
        )

        return {
            "id": column.id,
            "name": column.name,
            "position": column.position,
            "board_id": column.board_id,
            "updated_at": column.updated_at,
            "created_at": column.created_at,
            "deleted_at": column.deleted_at,
        }

    async def move_column_by_index(
        self, column_id: str, new_index: int, user: User
    ) -> dict:
        """Move a column to a new position by index."""
        # 1. Get the column
        column = await self.column_repo.get(column_id)
        if not column:
            raise NotFoundException("Column not found")

        # 2. Permission checks (same as before)
        board = await self.board_repo.get(column.board_id)
        if not board:
            raise NotFoundException("Board not found")

        project = await self.project_repo.get(board.project_id)
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to move this column")

        # 3. Get all columns in the board
        all_columns = await self.column_repo.get_by_board(board.id)
        all_columns.sort(key=lambda c: c.position)

        # Remove the column being moved
        all_columns = [c for c in all_columns if c.id != column_id]

        # 4. Validate index
        if new_index < 0 or new_index > len(all_columns):
            raise ValidationError(
                f"Invalid index. Must be between 0 and {len(all_columns)}"
            )

        # 5. Calculate the new position using fractional-indexing
        if new_index == 0:
            # Move to beginning
            first_column = all_columns[0] if all_columns else None
            if first_column:
                new_position = get_position_between(None, first_column.position)
            else:
                new_position = get_position_between(None, None)  # First item
        elif new_index == len(all_columns):
            # Move to end
            last_column = all_columns[-1] if all_columns else None
            if last_column:
                new_position = get_position_between(last_column.position, None)
            else:
                new_position = get_position_between(None, None)
        else:
            # Move between two columns
            prev_column = all_columns[new_index - 1]
            next_column = all_columns[new_index]
            new_position = get_position_between(
                prev_column.position, next_column.position
            )

        # 6. Update the column
        await self.column_repo.update(column.id, position=new_position)
        await self.session.commit()

        # 7. Log activity
        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="column_moved",
            details=f"Column '{column.name}' moved to index {new_index}",
        )

        return {"message": "Column moved successfully"}

    async def delete_column(
        self, column_id: uuid.UUID, user: User, permanent: bool = False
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

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to delete this column")

        if permanent:
            await self.column_repo.delete(column_id)
        else:
            await self.column_repo.soft_delete(column_id)

        await self.activity_service.log_activity(
            user_id=user.id,
            board_id=board.id,
            action="column_deleted",
            details=f"Column '{column.name}' deleted",
        )

        return {"message": "Column deleted successfully"}

    async def restore_column(self, column_id: uuid.UUID, user: User) -> dict:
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

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to restore this column")

        await self.column_repo.restore(column_id)
        return {"message": "Column restored successfully"}
