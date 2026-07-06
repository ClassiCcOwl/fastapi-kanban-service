import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.column import (
    ColumnCreate,
    ColumnMove,
    ColumnResponse,
    ColumnUpdate,
)
from app.schemas.common import MessageResponse
from app.services.column_service import ColumnService

router = APIRouter(prefix="/columns", tags=["Columns"])


@router.post("", response_model=ColumnResponse)
async def create_column(
    column_data: ColumnCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new column within a board.
    """
    service = ColumnService(session)
    return await service.create_column(
        board_id=column_data.board_id, name=column_data.name, user=current_user
    )


@router.get("/{column_id}", response_model=ColumnResponse)
async def get_column(
    column_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get column by ID.
    """
    service = ColumnService(session)
    return await service.get_column(column_id, current_user)


@router.get("/boards/{board_id}", response_model=List[ColumnResponse])
async def get_board_columns(
    board_id: uuid.UUID,
    include_deleted: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all columns in a board.
    """
    service = ColumnService(session)
    return await service.get_board_columns(board_id, current_user, include_deleted)


@router.put("/{column_id}", response_model=ColumnResponse)
async def update_column(
    column_id: uuid.UUID,
    column_data: ColumnUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update column details.
    """
    service = ColumnService(session)
    return await service.update_column(
        column_id=column_id, name=column_data.name, user=current_user
    )


@router.post("/{column_id}/move", response_model=MessageResponse)
async def move_column(
    column_id: uuid.UUID,
    move_data: ColumnMove,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Move a column to a new position.
    """
    service = ColumnService(session)
    await service.move_column_by_index(
        column_id=column_id, new_index=move_data.new_index, user=current_user
    )
    return {"message": "Column moved successfully"}


@router.delete("/{column_id}", response_model=MessageResponse)
async def delete_column(
    column_id: uuid.UUID,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a column (soft delete by default, permanent if specified).
    """
    service = ColumnService(session)
    await service.delete_column(column_id, current_user, permanent)
    return {"message": "Column deleted successfully"}


@router.post("/{column_id}/restore", response_model=MessageResponse)
async def restore_column(
    column_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted column.
    """
    service = ColumnService(session)
    await service.restore_column(column_id, current_user)
    return {"message": "Column restored successfully"}
