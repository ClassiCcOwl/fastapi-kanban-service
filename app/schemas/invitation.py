import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class InvitationCreate(BaseModel):
    org_id: uuid.UUID
    email: EmailStr


class InvitationResponse(BaseModel):
    id: uuid.UUID
    email: str
    org_id: uuid.UUID
    expires_at: datetime
    created_at: datetime
    inviter_id: uuid.UUID

    model_config = {"from_attributes": True}


class InvitationAccept(BaseModel):
    token: str


class InvitationListResponse(BaseModel):
    invitations: list[InvitationResponse]
    total: int
