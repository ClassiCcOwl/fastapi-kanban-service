import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.invitation import Invitation
from app.repositories.base import BaseRepository


class InvitationRepository(BaseRepository[Invitation]):
    def __init__(self, session: AsyncSession):
        super().__init__(Invitation, session)

    async def get_by_token(self, token: str) -> Optional[Invitation]:
        stmt = select(Invitation).where(Invitation.token == token)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_valid_token(self, token: str) -> Optional[Invitation]:
        stmt = select(Invitation).where(
            Invitation.token == token,
            Invitation.used_at.is_(None),
            Invitation.expires_at > datetime.now(timezone.utc),
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_org(self, org_id: uuid.UUID) -> List[Invitation]:
        stmt = select(Invitation).where(Invitation.org_id == org_id)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_email(self, email: str) -> List[Invitation]:
        stmt = select(Invitation).where(Invitation.email == email)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def mark_used(self, token: str) -> Optional[Invitation]:
        invitation = await self.get_by_token(token)
        if not invitation:
            return None
        invitation.used_at = datetime.now(timezone.utc)
        self.session.add(invitation)
        await self.session.commit()
        await self.session.refresh(invitation)
        return invitation

    async def get_org_invitations(self, org_id: uuid.UUID) -> List[Invitation]:
        stmt = select(Invitation).where(
            Invitation.org_id == org_id,
            Invitation.used_at.is_(None),
            Invitation.expires_at > datetime.now(timezone.utc),
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
