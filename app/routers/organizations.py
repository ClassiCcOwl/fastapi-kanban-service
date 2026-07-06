import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.rate_limiter import limiter
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.organization import (
    MemberResponse,
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationDetailResponse,
    OrganizationResponse,
    OrganizationUpdate,
)
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("", response_model=OrganizationResponse)
@limiter.limit("10/minute")
async def create_organization(
    request: Request,
    org_data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new organization.

    The creator becomes the owner.
    """
    service = OrganizationService(session)
    return await service.create_organization(
        name=org_data.name, owner=current_user, description=org_data.description
    )


@router.get("", response_model=List[OrganizationResponse])
async def get_user_organizations(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all organizations the current user is a member of.
    """
    service = OrganizationService(session)
    return await service.get_user_organizations(current_user)


@router.get("/{org_id}", response_model=OrganizationDetailResponse)
@router.get("/{org_id}")
async def get_organization(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get organization details by ID.
    """
    service = OrganizationService(session)
    return await service.get_organization(org_id, current_user)


@router.put("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: uuid.UUID,
    org_data: OrganizationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update organization details.

    Requires owner or admin role.
    """
    service = OrganizationService(session)
    return await service.update_organization(
        org_id=org_id,
        user=current_user,
        name=org_data.name,
        description=org_data.description,
    )


@router.delete("/{org_id}", response_model=MessageResponse)
async def delete_organization(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete organization (soft delete).

    Only the owner can delete the organization.
    """
    service = OrganizationService(session)
    await service.delete_organization(org_id, current_user)
    return {"message": "Organization deleted successfully"}


@router.post("/{org_id}/restore", response_model=MessageResponse)
async def restore_organization(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted organization.

    Only the owner can restore.
    """
    # Check if user is the owner
    service = OrganizationService(session)
    org = await service.org_repo.get(org_id)
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
        )
    if org.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the owner can restore the organization",
        )
    await service.org_repo.restore(org_id)
    return {"message": "Organization restored successfully"}


@router.get("/{org_id}/members", response_model=List[MemberResponse])
async def get_organization_members(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all members of an organization.
    """
    service = OrganizationService(session)
    return await service.get_members(org_id, current_user)


@router.put("/{org_id}/members/{user_id}/role", response_model=MessageResponse)
async def update_member_role(
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    role_data: MemberRoleUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update a member's role.

    Requires owner or admin role.
    """
    service = OrganizationService(session)
    await service.update_member_role(
        org_id=org_id,
        user_id=user_id,
        new_role=role_data.role,
        current_user=current_user,
    )
    return {"message": "Member role updated successfully"}


@router.delete("/{org_id}/members/{user_id}", response_model=MessageResponse)
async def remove_member_from_organization(
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Remove a member from the organization.

    Requires owner or admin role.
    """
    service = OrganizationService(session)
    await service.remove_member(org_id, user_id, current_user)
    return {"message": "Member removed successfully"}


@router.post("/{org_id}/leave", response_model=MessageResponse)
async def leave_organization(
    org_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Leave an organization.

    Users can leave on their own, except the owner who must transfer ownership first.
    """
    service = OrganizationService(session)
    await service.leave_organization(org_id, current_user)
    return {"message": "Left organization successfully"}
