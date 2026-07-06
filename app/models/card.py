import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column as SAColumn
from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, Relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models import (
        Activity,
        CardAssignment,
        ChecklistItem,
        Column,
        Comment,
        Label,
    )


class PriorityEnum(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Card(BaseModel, table=True):
    __tablename__ = "cards"

    title: str
    description: Optional[str] = None
    position: str
    column_id: uuid.UUID = Field(
        sa_column=SAColumn(
            UUID(as_uuid=True),
            ForeignKey("columns.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    priority: PriorityEnum = Field(
        default=PriorityEnum.medium, sa_type=SAEnum(PriorityEnum)
    )
    due_date: Optional[datetime] = Field(
        sa_column=SAColumn(TIMESTAMP(timezone=True), nullable=True)
    )

    # relationships
    column: "Column" = Relationship(back_populates="cards")
    labels: List["Label"] = Relationship(back_populates="card")
    checklist_items: List["ChecklistItem"] = Relationship(back_populates="card")
    comments: List["Comment"] = Relationship(back_populates="card")
    assignments: List["CardAssignment"] = Relationship(back_populates="card")
    activities: List["Activity"] = Relationship(back_populates="card")
