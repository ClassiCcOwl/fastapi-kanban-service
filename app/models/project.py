import uuid
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.board import Board
    from app.models.organization import Organization
    from app.models.user import User


class Project(BaseModel, table=True):
    __tablename__ = "projects"

    name: str
    description: Optional[str] = None
    org_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        )
    )
    owner_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    org: "Organization" = Relationship(back_populates="projects")
    owner: "User" = Relationship(back_populates="projects_owned")
    boards: List["Board"] = Relationship(back_populates="project")
