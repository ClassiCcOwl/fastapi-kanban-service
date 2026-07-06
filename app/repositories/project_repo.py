import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.project import Project
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, session: AsyncSession):
        super().__init__(Project, session)

    async def get_by_org(
        self, org_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Project]:
        stmt = select(Project).where(Project.org_id == org_id)
        if not include_deleted:
            stmt = stmt.where(Project.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_owner(
        self, owner_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Project]:
        stmt = select(Project).where(Project.owner_id == owner_id)
        if not include_deleted:
            stmt = stmt.where(Project.deleted_at.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_boards(self, project_id: uuid.UUID) -> Optional[Project]:

        stmt = (
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.boards))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_org_with_board(self, org_id: uuid.UUID) -> List[Project]:
        stmt = (
            select(Project)
            .where(Project.org_id == org_id)
            .where(Project.deleted_at.is_(None))
            .options(selectinload(Project.boards))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
