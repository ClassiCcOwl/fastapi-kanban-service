import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.comment import (
    CommentCreate,
    CommentResponse,
    CommentUpdate,
)
from app.schemas.common import MessageResponse
from app.services.comment_service import CommentService

router = APIRouter(prefix="/comments", tags=["Comments"])


@router.post("", response_model=CommentResponse)
async def create_comment(
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new comment on a card.
    """
    service = CommentService(session)
    return await service.create_comment(
        card_id=comment_data.card_id, text=comment_data.text, user=current_user
    )


@router.get("/{comment_id}", response_model=CommentResponse)
async def get_comment(
    comment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get comment by ID.
    """
    service = CommentService(session)
    return await service.get_comment(comment_id, current_user)


@router.get("/cards/{card_id}", response_model=List[CommentResponse])
async def get_card_comments(
    card_id: uuid.UUID,
    include_deleted: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all comments on a card.
    """
    service = CommentService(session)
    return await service.get_card_comments(card_id, current_user, include_deleted)


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: uuid.UUID,
    comment_data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update a comment.
    """
    service = CommentService(session)
    return await service.update_comment(
        comment_id=comment_id, text=comment_data.text, user=current_user
    )


@router.delete("/{comment_id}", response_model=MessageResponse)
async def delete_comment(
    comment_id: uuid.UUID,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a comment (soft delete by default, permanent if specified).
    """
    service = CommentService(session)
    await service.delete_comment(comment_id, current_user, permanent)
    return {"message": "Comment deleted successfully"}


@router.post("/{comment_id}/restore", response_model=MessageResponse)
async def restore_comment(
    comment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted comment.
    """
    service = CommentService(session)
    await service.restore_comment(comment_id, current_user)
    return {"message": "Comment restored successfully"}
