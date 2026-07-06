import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import Column as SAColumn
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.board import Board
    from app.models.card import Card


class Column(BaseModel, table=True):
    __tablename__ = "columns"

    name: str
    position: str  # lexicographic order string
    board_id: uuid.UUID = Field(
        sa_column=SAColumn(
            UUID(as_uuid=True),
            ForeignKey("boards.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    board: "Board" = Relationship(back_populates="columns")
    cards: List["Card"] = Relationship(back_populates="column")
