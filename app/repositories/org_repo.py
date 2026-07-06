import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.organization import Organization, OrgMember
from app.repositories.base import BaseRepository


class OrganizationRepository(BaseRepository[Organization]):
    def __init__(self, session: AsyncSession):
        super().__init__(Organization, session)

    async def get_by_name(self, name: str) -> Optional[Organization]:
        stmt = select(Organization).where(
            Organization.name == name, Organization.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_user_orgs(self, user_id: uuid.UUID) -> List[Organization]:
        stmt = (
            select(Organization)
            .join(OrgMember, Organization.id == OrgMember.org_id)
            .where(OrgMember.user_id == user_id, Organization.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_org_members(self, org_id: uuid.UUID) -> List[OrgMember]:
        stmt = (
            select(OrgMember)
            .where(OrgMember.org_id == org_id)
            .options(selectinload(OrgMember.user))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_org_member(
        self, org_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[OrgMember]:
        stmt = select(OrgMember).where(
            OrgMember.org_id == org_id, OrgMember.user_id == user_id
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def add_member(
        self, org_id: uuid.UUID, user_id: uuid.UUID, role: str = "member"
    ) -> OrgMember:
        org_member = OrgMember(org_id=org_id, user_id=user_id, role=role)
        self.session.add(org_member)
        await self.session.commit()
        await self.session.refresh(org_member)
        return org_member

    async def update_member_role(
        self, org_id: uuid.UUID, user_id: uuid.UUID, role: str
    ) -> Optional[OrgMember]:
        member = await self.get_org_member(org_id, user_id)
        if not member:
            return None
        member.role = role
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(member)
        return member

    async def remove_member(self, org_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        member = await self.get_org_member(org_id, user_id)
        if not member:
            return False
        await self.session.delete(member)
        await self.session.commit()
        return True
