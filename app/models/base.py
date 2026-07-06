import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime for PostgreSQL TIMESTAMP."""
    return datetime.now(timezone.utc)


class TimestampMixin(SQLModel):
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_type=TIMESTAMP(timezone=True),
    )

    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_type=TIMESTAMP(timezone=True),
    )


class UUIDMixin(SQLModel):
    id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_type=UUID(as_uuid=True),
        index=True,
    )


class SoftDeleteMixin(SQLModel):
    deleted_at: Optional[datetime] = Field(
        default_factory=None,
        sa_type=TIMESTAMP(timezone=True),
    )


# Combined mixin for most tables
class BaseModel(UUIDMixin, TimestampMixin, SoftDeleteMixin):
    pass


# For tables that don't need soft delete
class BaseModelNoDelete(UUIDMixin, TimestampMixin):
    pass
