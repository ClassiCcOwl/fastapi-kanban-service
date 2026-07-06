import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.notification import (
    NotificationResponse,
)
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationResponse])
async def get_my_notifications(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all notifications for the current user.
    """
    service = NotificationService(session)
    return await service.get_user_notifications(current_user, limit, offset)


@router.get("/unread", response_model=List[NotificationResponse])
async def get_unread_notifications(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get only unread notifications for the current user.
    """
    service = NotificationService(session)
    return await service.get_unread_notifications(current_user)


@router.get("/unread/count", response_model=dict)
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get count of unread notifications for the current user.
    """
    service = NotificationService(session)
    return await service.get_unread_count(current_user)


@router.get("/recent", response_model=List[NotificationResponse])
async def get_recent_notifications(
    limit: int = 5,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get the most recent notifications for the current user.
    """
    service = NotificationService(session)
    return await service.get_recent_notifications(current_user, limit)


@router.post("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Mark a specific notification as read.
    """
    service = NotificationService(session)
    return await service.mark_read(notification_id, current_user)


@router.post("/read-all", response_model=MessageResponse)
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Mark all notifications as read for the current user.
    """
    service = NotificationService(session)
    result = await service.mark_all_read(current_user)
    return {"message": f"{result['marked_read_count']} notifications marked as read"}


@router.delete("/{notification_id}", response_model=MessageResponse)
async def delete_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a specific notification.
    """
    service = NotificationService(session)
    await service.delete_notification(notification_id, current_user)
    return {"message": "Notification deleted successfully"}


@router.delete("/all", response_model=MessageResponse)
async def delete_all_notifications(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete all notifications for the current user.
    """
    service = NotificationService(session)
    result = await service.delete_all_notifications(current_user)
    return {"message": f"Deleted {result['deleted_count']} notifications"}


@router.get("/stats", response_model=dict)
async def get_notification_stats(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get notification statistics for the current user.
    """
    service = NotificationService(session)
    return await service.get_notification_stats(current_user)


@router.post("/cleanup", response_model=MessageResponse)
async def cleanup_old_notifications(
    days: int = 30,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Clean up notifications older than specified days.

    Requires admin role.
    """
    # TODO: Add admin check
    service = NotificationService(session)
    result = await service.cleanup_old_notifications(days)
    return {"message": result["message"], "deleted_count": result["deleted_count"]}
