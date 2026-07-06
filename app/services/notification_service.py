import uuid
from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.user import User
from app.repositories.notification_repo import NotificationRepository


class NotificationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.notification_repo = NotificationRepository(session)

    async def create_notification(
        self, user_id: uuid.UUID, message: str, link: str = None
    ) -> dict:
        """Create a new notification"""
        notification = await self.notification_repo.create(
            user_id=user_id, message=message, link=link
        )
        return {
            "id": notification.id,
            "user_id": notification.user_id,
            "message": notification.message,
            "read": notification.read,
            "link": notification.link,
            "created_at": notification.created_at.isoformat()
            if notification.created_at
            else None,
        }

    async def get_user_notifications(
        self, user: User, limit: int = 20, offset: int = 0
    ) -> List[dict]:
        """Get notifications for a user with pagination"""
        notifications = await self.notification_repo.get_by_user(user.id, limit, offset)

        return [
            {
                "id": n.id,
                "user_id": n.user_id,
                "message": n.message,
                "read": n.read,
                "link": n.link,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ]

    async def get_unread_notifications(self, user: User) -> List[dict]:
        """Get only unread notifications for a user"""
        notifications = await self.notification_repo.get_unread(user.id)

        return [
            {
                "id": n.id,
                "user_id": n.user_id,
                "message": n.message,
                "read": n.read,
                "link": n.link,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ]

    async def get_unread_count(self, user: User) -> dict:
        """Get count of unread notifications"""
        count = await self.notification_repo.get_unread_count(user.id)
        return {"unread_count": count}

    async def mark_read(self, notification_id: uuid.UUID, user: User) -> dict:
        """Mark a specific notification as read"""
        notification = await self.notification_repo.get(notification_id)
        if not notification:
            raise NotFoundException("Notification not found")

        if notification.user_id != user.id:
            raise PermissionDenied(
                "You don't have permission to mark this notification as read"
            )

        notification = await self.notification_repo.mark_read(notification_id)

        return {
            "id": notification.id,
            "user_id": notification.user_id,
            "message": notification.message,
            "read": notification.read,
            "link": notification.link,
            "updated_at": notification.updated_at.isoformat()
            if hasattr(notification, "updated_at")
            else None,
        }

    async def mark_all_read(self, user: User) -> dict:
        """Mark all notifications as read for a user"""
        count = await self.notification_repo.mark_all_read(user.id)
        return {"marked_read_count": count}

    async def delete_notification(self, notification_id: uuid.UUID, user: User) -> dict:
        """Delete a specific notification"""
        notification = await self.notification_repo.get(notification_id)
        if not notification:
            raise NotFoundException("Notification not found")

        if notification.user_id != user.id:
            raise PermissionDenied(
                "You don't have permission to delete this notification"
            )

        await self.notification_repo.delete(notification_id)
        return {"message": "Notification deleted successfully"}

    async def cleanup_old_notifications(self, days: int = 30) -> dict:
        """
        Clean up notifications older than specified days.
        Returns the number of deleted notifications.
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

        # Delete old notifications
        deleted_count = await self.notification_repo.cleanup_old_notifications(
            cutoff_date
        )

        return {
            "message": f"Cleaned up notifications older than {days} days",
            "deleted_count": deleted_count,
        }

    async def cleanup_old_read_notifications(self, days: int = 7) -> dict:
        """
        Clean up read notifications older than specified days.
        Returns the number of deleted notifications.
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

        # Delete old read notifications
        deleted_count = await self.notification_repo.cleanup_old_read_notifications(
            cutoff_date
        )

        return {
            "message": f"Cleaned up read notifications older than {days} days",
            "deleted_count": deleted_count,
        }

    async def get_notifications_by_date_range(
        self, user: User, start_date: datetime, end_date: datetime
    ) -> List[dict]:
        """Get notifications for a user within a date range"""
        notifications = await self.notification_repo.get_notifications_by_date_range(
            user.id, start_date, end_date
        )

        return [
            {
                "id": n.id,
                "user_id": n.user_id,
                "message": n.message,
                "read": n.read,
                "link": n.link,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ]

    async def delete_all_notifications(self, user: User) -> dict:
        """Delete all notifications for a user"""
        count = await self.notification_repo.delete_all_for_user(user.id)
        return {"message": f"Deleted {count} notifications", "deleted_count": count}

    async def get_notification_stats(self, user: User) -> dict:
        """Get notification statistics for a user"""
        total = await self.notification_repo.count_notifications(user.id)
        unread = await self.notification_repo.count_notifications(user.id, read=False)
        read = await self.notification_repo.count_notifications(user.id, read=True)

        return {
            "total": total,
            "unread": unread,
            "read": read,
            "unread_percentage": (unread / total * 100) if total > 0 else 0,
        }

    async def get_recent_notifications(self, user: User, limit: int = 5) -> List[dict]:
        """Get the most recent notifications for a user"""
        notifications = await self.notification_repo.get_most_recent(user.id, limit)

        return [
            {
                "id": n.id,
                "user_id": n.user_id,
                "message": n.message,
                "read": n.read,
                "link": n.link,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifications
        ]
