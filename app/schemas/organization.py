import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.organization import RoleEnum


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)


class OrganizationResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrganizationDetailResponse(OrganizationResponse):
    role: Optional[RoleEnum]
    joined_at: Optional[datetime]
    deleted_at: datetime


class MemberResponse(BaseModel):
    user_id: uuid.UUID
    email: str
    username: str
    full_name: Optional[str]
    role: RoleEnum
    joined_at: datetime

    model_config = {"from_attributes": True}


class MemberRoleUpdate(BaseModel):
    role: RoleEnum


class AddMemberRequest(BaseModel):
    user_id: uuid.UUID
    role: RoleEnum = RoleEnum.member
