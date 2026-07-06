import uuid
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlmodel import select

from app.models.comment import Comment
from app.repositories.base import BaseRepository


class CommentRepository(BaseRepository[Comment]):
    def __init__(self, session: AsyncSession):
        super().__init__(Comment, session)

    async def get_by_card(
        self, card_id: uuid.UUID, include_deleted: bool = False
    ) -> List[Comment]:
        stmt = select(Comment).where(Comment.card_id == card_id)
        if not include_deleted:
            stmt = stmt.where(Comment.deleted_at.is_(None))
        stmt = stmt.order_by(Comment.created_at)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_author(self, comment_id: uuid.UUID) -> Optional[Comment]:
        stmt = (
            select(Comment)
            .where(Comment.id == comment_id)
            .options(selectinload(Comment.author))
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_author(self, author_id: uuid.UUID) -> List[Comment]:
        stmt = (
            select(Comment)
            .where(Comment.author_id == author_id, Comment.deleted_at.is_(None))
            .order_by(Comment.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_recent_comments(
        self, board_id: uuid.UUID, limit: int = 10
    ) -> List[Comment]:
        stmt = (
            select(Comment)
            .join(Comment.card)
            .where(
                Comment.card.has(column_id=board_id),  # This might need adjustment
                Comment.deleted_at.is_(None),
            )
            .order_by(Comment.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
