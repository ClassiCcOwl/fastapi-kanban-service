import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.card import Card
from app.models.card_assignment import CardAssignment
from app.models.column import Column
from app.repositories.base import BaseRepository


class CardRepository(BaseRepository[Card]):
    def __init__(self, session: AsyncSession):
        super().__init__(Card, session)

    async def get_by_board_id(self, board_id: uuid.UUID):

        stmt = (
            select(Card)
            .join(Card.column)
            .where(Column.board_id == board_id, Card.deleted_at.is_(None))
            .options(
                selectinload(Card.assignments),
                selectinload(Card.column),
            )
        )

        result = await self.session.execute(stmt)
        cards = result.scalars().all()
        return cards

    async def get_by_column(
        self, column_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Card]:
        stmt = select(Card).where(Card.column_id == column_id)
        if not include_deleted:
            stmt = stmt.where(Card.deleted_at.is_(None))
        stmt = stmt.options(
            selectinload(Card.assignments),
            selectinload(Card.comments),
            selectinload(Card.labels),
            selectinload(Card.checklist_items),
        ).order_by(Card.position)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_assignments(self, card_id: uuid.UUID) -> Optional[Card]:
        stmt = (
            select(Card)
            .where(Card.id == card_id)
            .options(selectinload(Card.assignments).selectinload(CardAssignment.user))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_with_comments(self, card_id: uuid.UUID) -> Optional[Card]:
        stmt = (
            select(Card).where(Card.id == card_id).options(selectinload(Card.comments))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_full_card(self, card_id: uuid.UUID) -> Optional[Card]:
        stmt = (
            select(Card)
            .where(Card.id == card_id)
            .options(
                selectinload(Card.assignments),
                selectinload(Card.comments),
                selectinload(Card.labels),
                selectinload(Card.checklist_items),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()
