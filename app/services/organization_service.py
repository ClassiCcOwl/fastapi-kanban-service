import uuid
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.organization import RoleEnum
from app.models.user import User
from app.repositories.org_repo import OrganizationRepository
from app.repositories.user_repo import UserRepository


class OrganizationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.org_repo = OrganizationRepository(session)
        self.user_repo = UserRepository(session)

    async def create_organization(
        self, name: str, owner: User, description: str | None = None
    ) -> dict:
        # Check if organization name is taken
        existing = await self.org_repo.get_by_name(name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization name already taken",
            )

        # Create organization
        org = await self.org_repo.create(
            name=name, description=description, owner_id=owner.id
        )

        # Add owner as member
        await self.org_repo.add_member(org.id, owner.id, RoleEnum.owner.value)

        return {
            "id": org.id,
            "name": org.name,
            "description": org.description,
            "owner_id": org.owner_id,
            "created_at": org.created_at,
            "updated_at": org.updated_at,
        }

    async def get_organization(self, org_id: uuid.UUID, user: User) -> dict:
        org = await self.org_repo.get(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        # Check membership
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        return {
            "id": org.id,
            "name": org.name,
            "description": org.description,
            "owner_id": org.owner_id,
            "created_at": org.created_at,
            "updated_at": org.updated_at,
            "deleted_at": org.deleted_at,
            "role": member.role.value,
            "joined_at": member.joined_at,
        }

    async def get_user_organizations(self, user: User) -> List[dict]:
        orgs = await self.org_repo.get_user_orgs(user.id)
        return [
            {
                "id": org.id,
                "name": org.name,
                "description": org.description,
                "owner_id": org.owner_id,
                "created_at": org.created_at,
                "updated_at": org.updated_at,
            }
            for org in orgs
        ]

    async def update_organization(
        self,
        org_id: uuid.UUID,
        user: User,
        name: str | None = None,
        description: str | None = None,
    ) -> dict:
        org = await self.org_repo.get(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        # Check if user is owner or admin
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member or member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can update organization")

        if name:
            existing = await self.org_repo.get_by_name(name)
            if existing and existing.id != org_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Organization name already taken",
                )

        update_data = {}
        if name:
            update_data["name"] = name
        if description is not None:
            update_data["description"] = description

        if update_data:
            org = await self.org_repo.update(org_id, **update_data)

        return {
            "id": org.id,
            "name": org.name,
            "description": org.description,
            "owner_id": org.owner_id,
            "created_at": org.created_at,
            "updated_at": org.updated_at,
        }

    async def delete_organization(self, org_id: uuid.UUID, user: User) -> dict:
        org = await self.org_repo.get(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        # Only owner can delete
        if org.owner_id != user.id:
            raise PermissionDenied("Only the owner can delete the organization")

        await self.org_repo.soft_delete(org_id)
        return {"message": "Organization deleted successfully"}

    async def get_members(self, org_id: uuid.UUID, user: User) -> List[dict]:
        # Check membership
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        members = await self.org_repo.get_org_members(org_id)
        result = []
        for m in members:
            result.append(
                {
                    "user_id": m.user.id,
                    "email": m.user.email,
                    "username": m.user.username,
                    "full_name": m.user.full_name,
                    "role": m.role.value,
                    "joined_at": m.joined_at,
                }
            )
        return result

    async def update_member_role(
        self, org_id: uuid.UUID, user_id: uuid.UUID, new_role: str, current_user: User
    ) -> dict:
        # Check if current user has admin/owner rights
        member = await self.org_repo.get_org_member(org_id, current_user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can update member roles")

        # Can't change owner role (owner is special)
        target_member = await self.org_repo.get_org_member(org_id, user_id)
        if not target_member:
            raise NotFoundException("Member not found")

        if target_member.role == RoleEnum.owner:
            raise PermissionDenied("Cannot change the owner's role")

        # Convert string to enum
        try:
            new_role_enum = RoleEnum(new_role)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Must be one of: owner, admin, member, viewer",
            )

        # Only owner can promote to admin
        if new_role_enum == RoleEnum.admin and member.role != RoleEnum.owner:
            raise PermissionDenied("Only the owner can promote to admin")

        updated = await self.org_repo.update_member_role(org_id, user_id, new_role_enum)
        if not updated:
            raise NotFoundException("Member not found")

        return {
            "message": "Member role updated successfully",
            "user_id": user_id,
            "new_role": new_role_enum.value,
        }

    async def add_member(
        self, org_id: uuid.UUID, user_id: uuid.UUID, role: str, current_user: User
    ) -> dict:
        member = await self.org_repo.get_org_member(org_id, current_user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can add members")

        target_user = await self.user_repo.get(user_id)
        if not target_user:
            raise NotFoundException("User not found")

        existing_member = await self.org_repo.get_org_member(org_id, user_id)
        if existing_member:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User is already a member of this organization",
            )

        try:
            role_enum = RoleEnum(role)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid role. Must be one of: owner, admin, member, viewer",
            )

        added = await self.org_repo.add_member(org_id, user_id, role_enum.value)
        return {
            "id": added.user_id,
            "org_id": added.org_id,
            "role": added.role.value,
            "joined_at": added.joined_at,
        }

    async def remove_member(
        self, org_id: uuid.UUID, user_id: uuid.UUID, current_user: User
    ) -> dict:
        # Check if current user has admin/owner rights
        member = await self.org_repo.get_org_member(org_id, current_user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if member.role not in [RoleEnum.owner, RoleEnum.admin]:
            raise PermissionDenied("Only owners and admins can remove members")

        # Can't remove owner
        target_member = await self.org_repo.get_org_member(org_id, user_id)
        if not target_member:
            raise NotFoundException("Member not found")

        if target_member.role == RoleEnum.owner:
            raise PermissionDenied("Cannot remove the owner")

        # Can't remove yourself (if you're not owner)
        if user_id == current_user.id and member.role != RoleEnum.owner:
            raise PermissionDenied(
                "You cannot remove yourself unless you are the owner"
            )

        removed = await self.org_repo.remove_member(org_id, user_id)
        if not removed:
            raise NotFoundException("Member not found")

        return {"message": "Member removed successfully"}

    async def leave_organization(self, org_id: uuid.UUID, current_user: User) -> dict:
        member = await self.org_repo.get_org_member(org_id, current_user.id)
        if not member:
            raise NotFoundException("Membership not found")

        org = await self.org_repo.get(org_id)
        if not org:
            raise NotFoundException("Organization not found")

        if org.owner_id == current_user.id:
            raise PermissionDenied("Owner must transfer ownership before leaving")

        removed = await self.org_repo.remove_member(org_id, current_user.id)
        if not removed:
            raise NotFoundException("Membership not found")

        return {"message": "Left organization successfully"}
