import uuid
from datetime import datetime
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.activity import Activity
from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository[Activity]):
    def __init__(self, session: AsyncSession):
        super().__init__(Activity, session)

    async def get_by_board(
        self, board_id: uuid.UUID, limit: int = 50, offset: int = 0
    ) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(Activity.board_id == board_id)
            .order_by(Activity.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_user(self, user_id: uuid.UUID, limit: int = 20) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(Activity.user_id == user_id)
            .order_by(Activity.created_at.desc())
            .options(selectinload(Activity.user))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_card(self, card_id: uuid.UUID) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(Activity.card_id == card_id)
            .order_by(Activity.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_action(self, action: str) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(Activity.action == action)
            .order_by(Activity.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_date_range(
        self, board_id: uuid.UUID, start_date: datetime, end_date: datetime
    ) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(
                Activity.board_id == board_id,
                Activity.created_at >= start_date,
                Activity.created_at <= end_date,
            )
            .order_by(Activity.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_cuttoff_date(
        self, board_id: uuid.UUID, cutoff_date: datetime
    ) -> List[Activity]:
        stmt = (
            select(Activity)
            .where(
                Activity.board_id == board_id,
                Activity.created_at >= cutoff_date,
            )
            .order_by(Activity.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
