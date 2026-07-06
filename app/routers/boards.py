import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.board import (
    BoardCreate,
    BoardDetailResponse,
    BoardResponse,
    BoardUpdate,
)
from app.schemas.common import MessageResponse
from app.services.board_service import BoardService

router = APIRouter(prefix="/boards", tags=["Boards"])


@router.post("", response_model=BoardResponse)
async def create_board(
    board_data: BoardCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new board within a project.
    """
    service = BoardService(session)
    return await service.create_board(
        project_id=board_data.project_id, name=board_data.name, user=current_user
    )


@router.get("/{board_id}", response_model=BoardDetailResponse)
async def get_board(
    board_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get board by ID.
    """
    service = BoardService(session)
    return await service.get_board(board_id, current_user)


@router.get("/{board_id}/full", response_model=dict)
async def get_full_board(
    board_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get board with all columns and cards.
    """
    service = BoardService(session)
    return await service.get_full_board(board_id, current_user)


@router.get("/projects/{project_id}", response_model=List[BoardResponse])
async def get_project_boards(
    project_id: uuid.UUID,
    include_deleted: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all boards in a project.
    """
    service = BoardService(session)
    return await service.get_project_boards(project_id, current_user, include_deleted)


@router.put("/{board_id}", response_model=BoardResponse)
async def update_board(
    board_id: uuid.UUID,
    board_data: BoardUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update board details.
    """
    service = BoardService(session)
    return await service.update_board(
        board_id=board_id, name=board_data.name, user=current_user
    )


@router.delete("/{board_id}", response_model=MessageResponse)
async def delete_board(
    board_id: uuid.UUID,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a board (soft delete by default, permanent if specified).
    """
    service = BoardService(session)
    await service.delete_board(board_id, current_user, permanent)
    return {"message": "Board deleted successfully"}


@router.post("/{board_id}/restore", response_model=MessageResponse)
async def restore_board(
    board_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted board.
    """
    service = BoardService(session)
    await service.restore_board(board_id, current_user)
    return {"message": "Board restored successfully"}
