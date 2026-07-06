import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import delete, select

from app.models.notification import Notification
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, session: AsyncSession):
        super().__init__(Notification, session)

    async def get_by_user(
        self, user_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_unread(self, user_id: uuid.UUID) -> List[Notification]:
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id, Notification.read == False)
            .order_by(Notification.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_unread_count(self, user_id: uuid.UUID) -> int:
        stmt = select(Notification).where(
            Notification.user_id == user_id, Notification.read == False
        )
        result = await self.session.execute(stmt)
        return len(result.scalars().all())

    async def mark_read(self, notification_id: uuid.UUID) -> Optional[Notification]:
        notification = await self.get(notification_id)
        if not notification:
            return None
        notification.read = True
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def mark_all_read(self, user_id: uuid.UUID) -> int:
        notifications = await self.get_unread(user_id)
        for notification in notifications:
            notification.read = True
            self.session.add(notification)
        await self.session.commit()
        return len(notifications)

    async def get_old_unread(
        self, user_id: uuid.UUID, before: datetime
    ) -> List[Notification]:
        stmt = select(Notification).where(
            Notification.user_id == user_id,
            Notification.read == False,
            Notification.created_at <= before,
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def cleanup_old_notifications(self, before: datetime) -> int:
        """
        Delete notifications older than the specified date.
        Returns the number of deleted notifications.
        """
        stmt = delete(Notification).where(Notification.created_at <= before)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount  # Number of deleted rows

    async def cleanup_old_read_notifications(self, before: datetime) -> int:
        """
        Delete read notifications older than the specified date.
        Returns the number of deleted notifications.
        """
        stmt = delete(Notification).where(
            Notification.read == True, Notification.created_at <= before
        )
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount

    async def get_notifications_by_date_range(
        self, user_id: uuid.UUID, start_date: datetime, end_date: datetime
    ) -> List[Notification]:
        """
        Get notifications for a user within a date range
        """
        stmt = (
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.created_at >= start_date,
                Notification.created_at <= end_date,
            )
            .order_by(Notification.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def delete_all_for_user(self, user_id: uuid.UUID) -> int:
        """
        Delete all notifications for a user.
        Returns the number of deleted notifications.
        """
        stmt = delete(Notification).where(Notification.user_id == user_id)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount

    async def count_notifications(
        self, user_id: uuid.UUID, read: Optional[bool] = None
    ) -> int:
        """
        Count total notifications for a user, optionally filtered by read status.
        """
        stmt = select(Notification).where(Notification.user_id == user_id)
        if read is not None:
            stmt = stmt.where(Notification.read == read)
        result = await self.session.execute(stmt)
        return len(result.scalars().all())

    async def get_most_recent(
        self, user_id: uuid.UUID, limit: int = 5
    ) -> List[Notification]:
        """
        Get the most recent notifications for a user.
        """
        stmt = (
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
