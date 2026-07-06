import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import Column as SAColumn
from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.activity import Activity
    from app.models.column import Column
    from app.models.project import Project


class Board(BaseModel, table=True):
    __tablename__ = "boards"

    name: str
    project_id: uuid.UUID = Field(
        sa_column=SAColumn(
            UUID(as_uuid=True),
            ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    project: "Project" = Relationship(back_populates="boards")
    columns: List["Column"] = Relationship(back_populates="board")
    activities: List["Activity"] = Relationship(back_populates="board")
