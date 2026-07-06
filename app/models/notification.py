import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, Relationship

from app.models.base import UUIDMixin, utc_now

if TYPE_CHECKING:
    from app.models.user import User


class Notification(UUIDMixin, table=True):
    __tablename__ = "notifications"

    user_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    message: str
    read: bool = Field(default=False)
    created_at: datetime = Field(
        sa_column=Column(TIMESTAMP(timezone=True), nullable=False, default=utc_now)
    )
    link: Optional[str] = None

    # relationships
    user: "User" = Relationship(back_populates="notifications")
