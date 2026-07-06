import uuid
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException, PermissionDenied
from app.models.organization import RoleEnum
from app.models.user import User
from app.repositories.org_repo import OrganizationRepository
from app.repositories.project_repo import ProjectRepository


class ProjectService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.project_repo = ProjectRepository(session)
        self.org_repo = OrganizationRepository(session)

    async def create_project(
        self, org_id: uuid.UUID, name: str, user: User, description: str | None = None
    ) -> dict:
        # Check if user is a member of the organization
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        # Check if project name is taken in this organization
        org_projects = await self.project_repo.get_by_org(org_id)
        if any(p.name == name for p in org_projects):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Project name already exists in this organization",
            )

        # Create project
        project = await self.project_repo.create(
            name=name, description=description, org_id=org_id, owner_id=user.id
        )

        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "org_id": project.org_id,
            "owner_id": project.owner_id,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "deleted_at": project.deleted_at,
        }

    async def get_project(self, project_id: uuid.UUID, user: User) -> dict:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check membership
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "org_id": project.org_id,
            "owner_id": project.owner_id,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "deleted_at": project.deleted_at,
        }

    async def get_org_projects(
        self, org_id: uuid.UUID, user: User, include_deleted: bool = False
    ) -> List[dict]:
        # Check membership
        member = await self.org_repo.get_org_member(org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        projects = await self.project_repo.get_by_org(org_id, include_deleted)

        return [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "org_id": p.org_id,
                "owner_id": p.owner_id,
                "created_at": p.created_at,
                "updated_at": p.updated_at,
                "deleted_at": p.deleted_at,
            }
            for p in projects
        ]

    async def update_project(
        self,
        project_id: uuid.UUID,
        user: User,
        name: str | None = None,
        description: str | None = None,
    ) -> dict:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check if user is owner or has admin rights
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to update this project")

        # Check if name is taken
        if name:
            org_projects = await self.project_repo.get_by_org(project.org_id)
            if any(p.name == name and p.id != project_id for p in org_projects):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Project name already exists in this organization",
                )

        update_data = {}
        if name:
            update_data["name"] = name
        if description is not None:
            update_data["description"] = description

        if update_data:
            project = await self.project_repo.update(project_id, **update_data)

        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "org_id": project.org_id,
            "owner_id": project.owner_id,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "deleted_at": project.deleted_at,
        }

    async def delete_project(
        self, project_id: uuid.UUID, user: User, permanent: bool = False
    ) -> dict:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check if user is owner or has admin rights
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to delete this project")

        if permanent:
            await self.project_repo.delete(project_id)
        else:
            await self.project_repo.soft_delete(project_id)

        return {"message": "Project deleted successfully"}

    async def restore_project(self, project_id: uuid.UUID, user: User) -> dict:
        project = await self.project_repo.get(project_id)
        if not project:
            raise NotFoundException("Project not found")

        # Check if user is owner or has admin rights
        member = await self.org_repo.get_org_member(project.org_id, user.id)
        if not member:
            raise PermissionDenied("You are not a member of this organization")

        if (
            member.role not in [RoleEnum.owner, RoleEnum.admin]
            and project.owner_id != user.id
        ):
            raise PermissionDenied("You don't have permission to restore this project")

        await self.project_repo.restore(project_id)

        return {"message": "Project restored successfully"}
