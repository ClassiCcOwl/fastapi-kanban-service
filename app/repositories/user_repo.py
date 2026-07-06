import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_username(self, username: str) -> Optional[User]:
        stmt = select(User).where(User.username == username)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_active_users(self) -> List[User]:
        stmt = select(User).where(User.is_active == True)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_users_by_org(self, org_id: uuid.UUID) -> List[User]:
        from app.models.organization import OrgMember

        stmt = (
            select(User)
            .join(OrgMember, User.id == OrgMember.user_id)
            .where(OrgMember.org_id == org_id)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
