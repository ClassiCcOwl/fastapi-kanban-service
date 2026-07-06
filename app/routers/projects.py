import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Create a new project within an organization.
    """
    service = ProjectService(session)
    return await service.create_project(
        org_id=project_data.org_id,
        name=project_data.name,
        user=current_user,
        description=project_data.description,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get project by ID.
    """
    service = ProjectService(session)
    return await service.get_project(project_id, current_user)


@router.get("/organizations/{org_id}", response_model=List[ProjectResponse])
async def get_organization_projects(
    org_id: uuid.UUID,
    include_deleted: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Get all projects in an organization.
    """
    service = ProjectService(session)
    return await service.get_org_projects(org_id, current_user, include_deleted)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update project details.
    """
    service = ProjectService(session)
    return await service.update_project(
        project_id=project_id,
        user=current_user,
        name=project_data.name,
        description=project_data.description,
    )


@router.delete("/{project_id}", response_model=MessageResponse)
async def delete_project(
    project_id: uuid.UUID,
    permanent: bool = False,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Delete a project (soft delete by default, permanent if specified).
    """
    service = ProjectService(session)
    await service.delete_project(project_id, current_user, permanent)
    return {"message": "Project deleted successfully"}


@router.post("/{project_id}/restore", response_model=MessageResponse)
async def restore_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Restore a soft-deleted project.
    """
    service = ProjectService(session)
    await service.restore_project(project_id, current_user)
    return {"message": "Project restored successfully"}
