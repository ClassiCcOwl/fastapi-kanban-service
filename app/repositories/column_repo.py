import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.column import Column
from app.repositories.base import BaseRepository


class ColumnRepository(BaseRepository[Column]):
    def __init__(self, session: AsyncSession):
        super().__init__(Column, session)

    async def get_by_board(
        self, board_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Column]:
        stmt = select(Column).where(Column.board_id == board_id)
        if not include_deleted:
            stmt = stmt.where(Column.deleted_at.is_(None))
        stmt = stmt.order_by(Column.position)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_cards(self, column_id: uuid.UUID) -> Optional[Column]:
        stmt = (
            select(Column)
            .where(Column.id == column_id)
            .options(selectinload(Column.cards))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_board_columns_with_cards(self, board_id: uuid.UUID) -> List[Column]:
        stmt = (
            select(Column)
            .where(Column.board_id == board_id, Column.deleted_at.is_(None))
            .options(
                selectinload(Column.cards).where(Column.cards.deleted_at.is_(None))
            )
            .order_by(Column.position)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
