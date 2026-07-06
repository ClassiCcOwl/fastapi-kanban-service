import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.activity import ActivityResponse
from app.services.activity_service import ActivityService

router = APIRouter(prefix="/activities", tags=["Activities"])


@router.get("/boards/{board_id}", response_model=List[ActivityResponse])
async def get_board_activities(
    board_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activities for a board with pagination.
    """
    service = ActivityService(session)
    return await service.get_board_activities(
        board_id=board_id, user=current_user, limit=limit, offset=offset
    )


@router.get("/boards/{board_id}/recent", response_model=List[ActivityResponse])
async def get_recent_board_activities(
    board_id: uuid.UUID,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get recent activities for a board.
    """
    service = ActivityService(session)
    return await service.get_recent_board_activities(
        board_id=board_id, user=current_user, limit=limit
    )


@router.get("/cards/{card_id}", response_model=List[ActivityResponse])
async def get_card_activities(
    card_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activities for a card.
    """
    service = ActivityService(session)
    return await service.get_card_activities(card_id)


@router.get("/me", response_model=List[ActivityResponse])
async def get_my_activities(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activities for the current user.
    """
    service = ActivityService(session)
    return await service.get_user_activities(current_user, limit)


@router.get("/boards/{board_id}/date-range", response_model=List[ActivityResponse])
async def get_activities_by_date_range(
    board_id: uuid.UUID,
    start_date: str,
    end_date: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activities for a board within a date range.
    """
    try:
        start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use ISO format: YYYY-MM-DDTHH:MM:SS",
        )

    service = ActivityService(session)
    return await service.get_activities_by_date_range(
        board_id=board_id, start_date=start, end_date=end
    )
