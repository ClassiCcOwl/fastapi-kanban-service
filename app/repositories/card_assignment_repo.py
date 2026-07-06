import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.card_assignment import CardAssignment
from app.repositories.base import BaseRepository


class CardAssignmentRepository(BaseRepository[CardAssignment]):
    def __init__(self, session: AsyncSession):
        super().__init__(CardAssignment, session)

    async def get_by_card_and_user(
        self, card_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[CardAssignment]:
        """Get a specific assignment by card and user."""
        return await self.session.get(CardAssignment, (card_id, user_id))

    async def get_by_user(self, user_id: uuid.UUID) -> Optional[CardAssignment]:
        """Get a specific assignment by user."""
        card_assigned = await self.session.execute(
            select(CardAssignment).where(CardAssignment.user_id == user_id)
        )
        return card_assigned.scalars().all()

    async def create_assignment(
        self, card_id: uuid.UUID, user_id: uuid.UUID
    ) -> CardAssignment:
        """Create a new assignment."""
        assignment = CardAssignment(card_id=card_id, user_id=user_id)
        self.session.add(assignment)
        await self.session.commit()
        await self.session.refresh(assignment)
        return assignment

    async def delete_assignment(self, card_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Delete a specific assignment."""
        assignment = await self.get_by_card_and_user(card_id, user_id)
        if not assignment:
            return False
        await self.session.delete(assignment)
        await self.session.commit()
        return True

    async def is_user_assigned(self, card_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Check if a user is assigned to a card."""
        assignment = await self.get_by_card_and_user(card_id, user_id)
        return assignment is not None
