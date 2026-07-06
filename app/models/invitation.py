import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, Relationship

from app.models.base import UUIDMixin, utc_now

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.user import User


def invitation_expires() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=7)


class Invitation(UUIDMixin, table=True):
    __tablename__ = "invitations"

    email: str = Field(max_length=255)
    org_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    token: str = Field(unique=True, index=True)
    expires_at: datetime = Field(
        sa_column=Column(
            TIMESTAMP(timezone=True), nullable=False, default=invitation_expires
        )
    )
    used_at: Optional[datetime] = Field(
        sa_column=Column(TIMESTAMP(timezone=True), nullable=True)
    )
    inviter_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    created_at: datetime = Field(
        sa_column=Column(TIMESTAMP(timezone=True), nullable=False, default=utc_now)
    )

    # relationships
    inviter: "User" = Relationship()
    organization: "Organization" = Relationship()
