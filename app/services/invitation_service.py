import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.organization import RoleEnum
from app.models.user import User
from app.repositories.invitation_repo import InvitationRepository
from app.repositories.org_repo import OrganizationRepository
from app.repositories.user_repo import UserRepository
from app.tasks.email_tasks import send_invite_email


class InvitationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.invite_repo = InvitationRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.user_repo = UserRepository(session)

    async def create_invitation(
        self, org_id: uuid.UUID, email: str, inviter: User
    ) -> dict:
        # Check if inviter has permission
        member = await self.org_repo.get_org_member(org_id, inviter.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can invite members")

        # Check if user already exists
        existing_user = await self.user_repo.get_by_email(email)
        if existing_user:
            # Check if already a member
            existing_member = await self.org_repo.get_org_member(
                org_id, existing_user.id
            )
            if existing_member:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="User is already a member of this organization",
                )

        # Check for existing pending invitation
        existing_invites = await self.invite_repo.get_by_email(email)
        for invite in existing_invites:
            if (
                invite.org_id == org_id
                and not invite.used_at
                and invite.expires_at > datetime.now(timezone.utc)
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="An invitation already exists for this email",
                )

        # Generate token
        token = secrets.token_urlsafe(32)

        # Get organization name
        org = await self.org_repo.get(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        # Create invitation
        invitation = await self.invite_repo.create(
            email=email,
            org_id=org_id,
            token=token,
            inviter_id=inviter.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

        # Send email
        send_invite_email.delay(
            to_email=email,
            org_name=org.name,
            token=token,
            inviter_name=inviter.full_name or inviter.username,
        )

        return {
            "id": invitation.id,
            "email": invitation.email,
            "org_id": invitation.org_id,
            "expires_at": invitation.expires_at,
            "created_at": invitation.created_at,
            "inviter_id": invitation.inviter_id,
        }

    async def accept_invitation(self, token: str, user: User) -> dict:
        # Validate token
        invitation = await self.invite_repo.get_valid_token(token)
        if not invitation:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired invitation token",
            )

        # Check if user email matches invitation email
        if user.email != invitation.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation is for a different email address",
            )

        # Check if user is already a member
        existing_member = await self.org_repo.get_org_member(invitation.org_id, user.id)
        if existing_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are already a member of this organization",
            )

        # Add user to organization
        await self.org_repo.add_member(
            org_id=invitation.org_id, user_id=user.id, role=RoleEnum.member.value
        )

        # Mark invitation as used
        await self.invite_repo.mark_used(token)

        return {"message": "Successfully joined the organization"}

    async def get_invitations(self, org_id: uuid.UUID, user: User) -> list:
        # Check permission
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can view invitations")

        invitations = await self.invite_repo.get_org_invitations(org_id)

        return [
            {
                "id": inv.id,
                "email": inv.email,
                "org_id": inv.org_id,
                "expires_at": inv.expires_at,
                "created_at": inv.created_at,
                "inviter_id": inv.inviter_id,
            }
            for inv in invitations
        ]

    async def revoke_invitation(
        self, invite_id: uuid.UUID, org_id: uuid.UUID, user: User
    ) -> dict:
        # Check permission
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can revoke invitations")

        invitation = await self.invite_repo.get(invite_id)
        if not invitation:
            raise NotFoundException("Invitation not found")

        if invitation.org_id != org_id:
            raise PermissionDenied(
                "This invitation belongs to a different organization"
            )

        if invitation.used_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This invitation has already been used",
            )

        # Delete invitation
        await self.invite_repo.delete(invite_id)

        return {"message": "Invitation revoked successfully"}

    async def check_invitation_token(self, token: str) -> bool:
        invitation = await self.invite_repo.get_valid_token(token)
        return invitation is not None
