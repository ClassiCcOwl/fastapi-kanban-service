from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlmodel import Field, Relationship

from app.models.base import BaseModelNoDelete

if TYPE_CHECKING:
    from app.models import (
        Activity,
        CardAssignment,
        Comment,
        Notification,
        Organization,
        OrgMember,
        Project,
    )


class User(BaseModelNoDelete, table=True):
    __tablename__ = "users"

    username: str = Field(unique=True, index=True, max_length=50)
    email: str = Field(unique=True, index=True, max_length=255)
    hashed_password: str
    is_active: bool = Field(default=True)
    full_name: Optional[str] = None
    last_login: Optional[datetime] = Field(
        sa_type=TIMESTAMP(timezone=True),
        nullable=True,
    )

    # relationships
    org_memberships: List["OrgMember"] = Relationship(back_populates="user")
    projects_owned: List["Project"] = Relationship(back_populates="owner")
    cards_assigned: List["CardAssignment"] = Relationship(back_populates="user")
    comments: List["Comment"] = Relationship(back_populates="author")
    activities: List["Activity"] = Relationship(back_populates="user")
    notifications: List["Notification"] = Relationship(back_populates="user")
    organizations_owned: List["Organization"] = Relationship(back_populates="owner")
