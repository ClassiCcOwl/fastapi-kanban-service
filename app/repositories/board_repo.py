import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.board import Board
from app.models.column import Column
from app.repositories.base import BaseRepository


class BoardRepository(BaseRepository[Board]):
    def __init__(self, session: AsyncSession):
        super().__init__(Board, session)

    async def get_by_project(
        self, project_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Board]:
        stmt = select(Board).where(Board.project_id == project_id)
        if not include_deleted:
            stmt = stmt.where(Board.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_columns(self, board_id: uuid.UUID) -> Optional[Board]:
        stmt = (
            select(Board)
            .where(Board.id == board_id)
            .options(selectinload(Board.columns))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_full_board(self, board_id: uuid.UUID) -> Optional[Board]:
        stmt = (
            select(Board)
            .where(Board.id == board_id)
            .options(selectinload(Board.columns).selectinload(Column.cards))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()
