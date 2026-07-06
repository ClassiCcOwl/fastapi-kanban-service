import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.stats import (
    ActivityStatsResponse,
    BoardStatsResponse,
    MemberStatsResponse,
    OrganizationStatsResponse,
)
from app.services.stats_service import StatsService

router = APIRouter(prefix="/stats", tags=["Stats"])


@router.get("/boards/{board_id}", response_model=BoardStatsResponse)
async def get_board_stats(
    board_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get comprehensive statistics for a board.
    """
    service = StatsService(session)
    return await service.get_board_stats(board_id, current_user)


@router.get("/boards/{board_id}/activity", response_model=ActivityStatsResponse)
async def get_board_activity_stats(
    board_id: uuid.UUID,
    days: int = 7,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activity statistics for a board over a period.
    """
    service = StatsService(session)
    return await service.get_board_activity_stats(board_id, current_user, days)


@router.get("/organizations/{org_id}", response_model=OrganizationStatsResponse)
async def get_organization_stats(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get organization-level statistics.
    """
    service = StatsService(session)
    return await service.get_org_stats(org_id, current_user)


@router.get("/organizations/{org_id}/members", response_model=List[MemberStatsResponse])
async def get_member_stats(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get statistics for each member in an organization.
    """
    service = StatsService(session)
    return await service.get_member_stats(org_id, current_user)


@router.get("/cards/{card_id}")
async def get_card_stats(
    card_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get statistics for a specific card.
    """
    service = StatsService(session)
    return await service.get_card_stats(card_id, current_user)


@router.get("/users/{user_id}")
async def get_user_stats(
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get statistics for a specific user.
    """
    service = StatsService(session)
    return await service.get_user_stats(user_id, current_user)


@router.get("/organizations/{org_id}/activity")
async def get_organization_activity_summary(
    org_id: uuid.UUID,
    days: int = 7,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get activity summary for an organization over a period.
    """
    service = StatsService(session)
    return await service.get_org_activity_summary(org_id, current_user, days)
