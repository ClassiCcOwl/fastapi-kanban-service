import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.card import Card
    from app.models.user import User


class Comment(BaseModel, table=True):
    __tablename__ = "comments"

    text: str
    author_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    card_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("cards.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    author: "User" = Relationship(back_populates="comments")
    card: "Card" = Relationship(back_populates="comments")
