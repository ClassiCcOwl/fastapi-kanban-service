import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, ForeignKey
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlmodel import Field, Relationship, SQLModel

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User

from .base import utc_now


class RoleEnum(str, enum.Enum):
    owner = "owner"
    admin = "admin"
    member = "member"
    viewer = "viewer"


class Organization(BaseModel, table=True):
    __tablename__ = "organizations"

    name: str = Field(max_length=255)
    description: Optional[str] = None
    owner_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        )
    )

    # relationships
    owner: "User" = Relationship(back_populates="organizations_owned")
    members: List["OrgMember"] = Relationship(back_populates="org")
    projects: List["Project"] = Relationship(back_populates="org")


class OrgMember(SQLModel, table=True):
    __tablename__ = "org_members"

    user_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        )
    )
    org_id: uuid.UUID = Field(
        sa_column=Column(
            UUID(as_uuid=True),
            ForeignKey("organizations.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        )
    )
    role: RoleEnum = Field(default=RoleEnum.member, sa_type=SAEnum(RoleEnum))
    joined_at: datetime = Field(
        sa_column=Column(TIMESTAMP(timezone=True), nullable=False, default=utc_now)
    )

    # relationships
    user: "User" = Relationship(back_populates="org_memberships")
    org: "Organization" = Relationship(back_populates="members")
