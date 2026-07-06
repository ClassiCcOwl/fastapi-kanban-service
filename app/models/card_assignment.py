import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.card import Card
    from app.models.user import User


class CardAssignment(SQLModel, table=True):
    __tablename__ = "card_assignments"

    card_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("cards.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        )
    )
    user_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        )
    )

    # relationships
    card: "Card" = Relationship(back_populates="assignments")
    user: "User" = Relationship(back_populates="cards_assigned")
