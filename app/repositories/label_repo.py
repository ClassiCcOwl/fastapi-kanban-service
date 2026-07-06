from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.label import Label
from app.repositories.base import BaseRepository
import uuid


class LabelRepository(BaseRepository[Label]):
    def __init__(self, session: AsyncSession):
        super().__init__(Label, session)

    async def get_by_card(self, card_id: uuid.UUID) -> List[Label]:
        stmt = select(Label).where(Label.card_id == card_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_name(self, card_id: uuid.UUID, name: str) -> Optional[Label]:
        stmt = select(Label).where(Label.card_id == card_id, Label.name == name)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def delete_by_card(self, card_id: uuid.UUID) -> int:
        labels = await self.get_by_card(card_id)
        for label in labels:
            await self.session.delete(label)
        await self.session.commit()
        return len(labels)
