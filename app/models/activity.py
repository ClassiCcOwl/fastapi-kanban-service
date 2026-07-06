import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, Relationship

from app.models.base import UUIDMixin, utc_now

if TYPE_CHECKING:
    from app.models.board import Board
    from app.models.card import Card
    from app.models.user import User


class Activity(UUIDMixin, table=True):
    __tablename__ = "activities"

    user_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    board_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("boards.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    action: str  # e.g., "card_moved", "card_created", "comment_added"
    details: Optional[str] = None
    created_at: datetime = Field(
        sa_column=Column(TIMESTAMP(timezone=True), nullable=False, default=utc_now)
    )

    # optional card reference
    card_id: Optional[uuid.UUID] = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("cards.id", ondelete="SET NULL"),
            nullable=True,
        )
    )

    # relationships
    user: "User" = Relationship(back_populates="activities")
    board: "Board" = Relationship(back_populates="activities")
    card: Optional["Card"] = Relationship(back_populates="activities")
