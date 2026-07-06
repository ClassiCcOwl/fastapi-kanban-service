import uuid
from typing import List

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.rate_limiter import limiter
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.invitation import (
    InvitationAccept,
    InvitationCreate,
    InvitationResponse,
)
from app.services.invitation_service import InvitationService

router = APIRouter(prefix="/invitations", tags=["Invitations"])


@router.post("", response_model=InvitationResponse)
@limiter.limit("20/minute")
async def create_invitation(
    request: Request,
    invite_data: InvitationCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create an invitation to join an organization.

    Requires owner or admin role in the organization.
    """
    service = InvitationService(session)
    return await service.create_invitation(
        org_id=invite_data.org_id, email=invite_data.email, inviter=current_user
    )


@router.get("/accept", response_model=MessageResponse)
@limiter.limit("10/minute")
async def accept_invitation(
    request: Request,
    token: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Accept an invitation to join an organization.
    """
    service = InvitationService(session)
    await service.accept_invitation(token, current_user)
    return {"message": "Successfully joined the organization"}


@router.get("/organizations/{org_id}", response_model=List[InvitationResponse])
async def get_organization_invitations(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all invitations for an organization.

    Requires owner or admin role.
    """
    service = InvitationService(session)
    return await service.get_invitations(org_id, current_user)


@router.delete("/organizations/{org_id}/{invite_id}", response_model=MessageResponse)
async def revoke_invitation(
    org_id: uuid.UUID,
    invite_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Revoke an invitation.

    Requires owner or admin role in the organization.
    """
    service = InvitationService(session)
    await service.revoke_invitation(invite_id, org_id, current_user)
    return {"message": "Invitation revoked successfully"}


@router.get("/check/{token}", response_model=dict)
async def check_invitation_token(
    token: str, session: AsyncSession = Depends(get_session)
):
    """
    Check if an invitation token is valid.
    """
    service = InvitationService(session)
    is_valid = await service.check_invitation_token(token)
    return {"valid": is_valid}
