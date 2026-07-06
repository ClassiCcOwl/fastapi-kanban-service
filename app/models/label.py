import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship

from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.card import Card


class Label(UUIDMixin, TimestampMixin, table=True):
    __tablename__ = "labels"

    name: str
    color: str  # hex code
    card_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("cards.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    card: "Card" = Relationship(back_populates="labels")
