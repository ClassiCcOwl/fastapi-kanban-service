import uuid
from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.activity_repo import ActivityRepository


class ActivityService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.activity_repo = ActivityRepository(session)

    async def log_activity(
        self,
        user_id: uuid.UUID,
        board_id: uuid.UUID,
        action: str,
        details: str = None,
        card_id: uuid.UUID = None,
    ) -> dict:
        """Log an activity entry"""
        activity = await self.activity_repo.create(
            user_id=user_id,
            board_id=board_id,
            action=action,
            details=details,
            card_id=card_id,
        )
        return {
            "id": activity.id,
            "user_id": activity.user_id,
            "board_id": activity.board_id,
            "action": activity.action,
            "details": activity.details,
            "card_id": activity.card_id,
            "created_at": activity.created_at.isoformat()
            if activity.created_at
            else None,
        }

    async def get_board_activities(
        self, board_id: uuid.UUID, user: User, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        """Get activities for a board with pagination"""
        activities = await self.activity_repo.get_by_board(board_id, limit, offset)

        return [
            {
                "id": a.id,
                "user_id": a.user_id,
                "user_username": a.user.username if hasattr(a, "user") else None,
                "board_id": a.board_id,
                "action": a.action,
                "details": a.details,
                "card_id": a.card_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in activities
        ]

    async def get_recent_board_activities(
        self, board_id: uuid.UUID, user: User, limit: int = 20
    ) -> List[dict]:
        return await self.get_board_activities(board_id, user, limit=limit, offset=0)

    async def get_user_activities(self, user: User, limit: int = 20) -> List[dict]:
        """Get activities for a specific user"""
        activities = await self.activity_repo.get_by_user(user.id, limit)

        return [
            {
                "id": a.id,
                "user_id": a.user_id,
                "user_username": a.user.username,
                "board_id": a.board_id,
                "action": a.action,
                "details": a.details,
                "card_id": a.card_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in activities
        ]

    async def get_card_activities(self, card_id: uuid.UUID) -> List[dict]:
        """Get activities for a specific card"""
        # Check card permissions would go here
        activities = await self.activity_repo.get_by_card(card_id)

        return [
            {
                "id": a.id,
                "user_id": a.user_id,
                "user_username": a.user.username if hasattr(a, "user") else None,
                "board_id": a.board_id,
                "action": a.action,
                "details": a.details,
                "card_id": a.card_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in activities
        ]

    async def get_activities_by_date_range(
        self, board_id: uuid.UUID, start_date: datetime, end_date: datetime
    ) -> List[dict]:
        """Get activities within a date range"""
        activities = await self.activity_repo.get_by_date_range(
            board_id, start_date, end_date
        )

        return [
            {
                "id": a.id,
                "user_id": a.user_id,
                "user_username": a.user.username if hasattr(a, "user") else None,
                "board_id": a.board_id,
                "action": a.action,
                "details": a.details,
                "card_id": a.card_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in activities
        ]

    async def get_activities_by_days_period(
        self, board_id: uuid.UUID, period_days: int
    ):
        """Get activities within cutoff_date"""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=period_days)
        return await self.activity_repo.get_by_cuttoff_date(board_id, cutoff_date)
