import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.checklist import ChecklistItem
from app.repositories.base import BaseRepository


class ChecklistRepository(BaseRepository[ChecklistItem]):
    def __init__(self, session: AsyncSession):
        super().__init__(ChecklistItem, session)

    async def get_by_card(self, card_id: uuid.UUID) -> List[ChecklistItem]:
        stmt = select(ChecklistItem).where(ChecklistItem.card_id == card_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_checked(self, card_id: uuid.UUID) -> List[ChecklistItem]:
        stmt = select(ChecklistItem).where(
            ChecklistItem.card_id == card_id, ChecklistItem.checked == True
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_unchecked(self, card_id: uuid.UUID) -> List[ChecklistItem]:
        stmt = select(ChecklistItem).where(
            ChecklistItem.card_id == card_id, ChecklistItem.checked == False
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def toggle_check(self, item_id: uuid.UUID) -> Optional[ChecklistItem]:
        item = await self.get(item_id)
        if not item:
            return None
        item.checked = not item.checked
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)
        return item
