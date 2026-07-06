import uuid
from datetime import datetime, timezone
from typing import Generic, List, Optional, Type, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel, select

ModelType = TypeVar("ModelType", bound=SQLModel)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def create(self, **kwargs) -> ModelType:
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def get(self, id: uuid.UUID) -> Optional[ModelType]:
        return await self.session.get(self.model, id)

    async def get_all(self, **filters) -> List[ModelType]:
        stmt = select(self.model)
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update(self, id: uuid.UUID, **kwargs) -> Optional[ModelType]:
        instance = await self.get(id)
        if not instance:
            return None
        for key, value in kwargs.items():
            setattr(instance, key, value)

        instance.updated_at = datetime.now(timezone.utc)
        self.session.add(instance)
        await self.session.commit()
        await self.session.refresh(instance)
        return instance

    async def delete(self, id: uuid.UUID) -> bool:
        instance = await self.get(id)
        if not instance:
            return False
        await self.session.delete(instance)
        await self.session.commit()
        return True

    async def soft_delete(self, id: uuid.UUID) -> Optional[ModelType]:
        instance = await self.get(id)
        if not instance:
            return None
        if hasattr(instance, "deleted_at"):
            instance.deleted_at = datetime.now(timezone.utc)
            self.session.add(instance)
            await self.session.commit()
            await self.session.refresh(instance)
        return instance

    async def restore(self, id: uuid.UUID) -> Optional[ModelType]:
        instance = await self.get(id)
        if not instance:
            return None
        if hasattr(instance, "deleted_at"):
            instance.deleted_at = None
            self.session.add(instance)
            await self.session.commit()
            await self.session.refresh(instance)
        return instance

    async def exists(self, **filters) -> bool:
        stmt = select(self.model)
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        result = await self.session.execute(stmt)
        return result.scalars().first() is not None
