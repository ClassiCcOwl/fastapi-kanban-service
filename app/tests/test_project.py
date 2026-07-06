import pytest
import pytest_asyncio
from httpx import AsyncClient

from .conftest import API_PREFIX


class TestProjects:
    """Test project endpoints."""

    @pytest_asyncio.fixture(scope="function")
    async def test_organization(self, client: AsyncClient, auth_headers: dict) -> dict:
        """Create a test organization and return its data."""
        response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={
                "name": "Project Test Org",
                "description": "Organization for project tests",
            },
        )
        return response.json()

    @pytest.mark.asyncio
    async def test_create_project(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test creating a project."""
        org_id = test_organization["id"]
        project_data = {
            "org_id": org_id,
            "name": "Test Project",
            "description": "A test project",
        }
        response = await client.post(
            f"{API_PREFIX}/projects", headers=auth_headers, json=project_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == project_data["name"]
        assert data["description"] == project_data["description"]
        assert data["org_id"] == org_id
        assert "id" in data
        assert "owner_id" in data

    @pytest.mark.asyncio
    async def test_create_project_duplicate_name(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test creating a project with duplicate name in same org."""
        org_id = test_organization["id"]
        project_data = {
            "org_id": org_id,
            "name": "Duplicate Project",
            "description": "Test duplicate",
        }
        # Create first project
        await client.post(
            f"{API_PREFIX}/projects", headers=auth_headers, json=project_data
        )
        # Try to create second with same name
        response = await client.post(
            f"{API_PREFIX}/projects", headers=auth_headers, json=project_data
        )
        assert response.status_code == 400
        assert "Project name already exists in this organization" in response.text

    @pytest.mark.asyncio
    async def test_get_project(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test getting a specific project."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Get Project Test",
                "description": "Test description",
            },
        )
        project_id = project_response.json()["id"]

        # Get project
        response = await client.get(
            f"{API_PREFIX}/projects/{project_id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Get Project Test"
        assert data["description"] == "Test description"
        assert data["id"] == project_id
        assert data["org_id"] == org_id

    @pytest.mark.asyncio
    async def test_get_project_not_found(self, client: AsyncClient, auth_headers: dict):
        """Test getting non-existent project."""
        response = await client.get(
            f"{API_PREFIX}/projects/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
        )
        assert response.status_code == 404
        assert "Project not found" in response.text

    @pytest.mark.asyncio
    async def test_get_organization_projects(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test getting all projects in an organization."""
        org_id = test_organization["id"]
        # Create two projects
        await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Project 1",
                "description": "First project",
            },
        )
        await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Project 2",
                "description": "Second project",
            },
        )

        response = await client.get(
            f"{API_PREFIX}/projects/organizations/{org_id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2
        project_names = [p["name"] for p in data]
        assert "Project 1" in project_names
        assert "Project 2" in project_names

    @pytest.mark.asyncio
    async def test_update_project(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test updating a project."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Update Test",
                "description": "Original description",
            },
        )
        project_id = project_response.json()["id"]

        # Update project
        response = await client.put(
            f"{API_PREFIX}/projects/{project_id}",
            headers=auth_headers,
            json={"name": "Updated Project Name", "description": "Updated description"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Project Name"
        assert data["description"] == "Updated description"

    @pytest.mark.asyncio
    async def test_update_project_not_member(
        self,
        client: AsyncClient,
        auth_headers: dict,
        auth_headers2: dict,
        test_organization: dict,
    ):
        """Test updating a project as non-member."""
        org_id = test_organization["id"]
        # Create project with user1
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Update Perm Test",
                "description": "Permission test",
            },
        )
        project_id = project_response.json()["id"]

        # Try to update with user2 (not member)
        response = await client.put(
            f"{API_PREFIX}/projects/{project_id}",
            headers=auth_headers2,
            json={"name": "Hacked Name"},
        )

        data = response.json()
        assert response.status_code == 403
        assert data["detail"] == "You are not a member of this organization"

    @pytest.mark.asyncio
    async def test_delete_project(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test deleting a project (soft delete)."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Delete Test",
                "description": "To be deleted",
            },
        )
        project_id = project_response.json()["id"]

        # Delete project
        response = await client.delete(
            f"{API_PREFIX}/projects/{project_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert "Project deleted successfully" in response.text

        # Try to get deleted project
        get_response = await client.get(
            f"{API_PREFIX}/projects/{project_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["deleted_at"] is not None, (
            "deleted_at should be set for soft-deleted org"
        )
        assert data["name"] == "Delete Test"

    @pytest.mark.asyncio
    async def test_delete_project_permanent(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test permanent deletion of a project."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Permanent Delete",
                "description": "To be deleted permanently",
            },
        )
        project_id = project_response.json()["id"]

        # Delete project permanently
        response = await client.delete(
            f"{API_PREFIX}/projects/{project_id}?permanent=true", headers=auth_headers
        )
        assert response.status_code == 200

        # Try to restore (should fail)
        restore_response = await client.post(
            f"{API_PREFIX}/projects/{project_id}/restore", headers=auth_headers
        )
        assert restore_response.status_code == 404

    @pytest.mark.asyncio
    async def test_restore_project(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test restoring a soft-deleted project."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Restore Test",
                "description": "To be restored",
            },
        )
        project_id = project_response.json()["id"]

        # Delete project
        get_response = await client.delete(
            f"{API_PREFIX}/projects/{project_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        # Restore project
        response = await client.post(
            f"{API_PREFIX}/projects/{project_id}/restore", headers=auth_headers
        )
        assert response.status_code == 200
        assert "Project restored successfully" in response.text

        # Get restored project
        get_response = await client.get(
            f"{API_PREFIX}/projects/{project_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["deleted_at"] is None, "deleted_at should be None after restore"
        assert data["name"] == "Restore Test"

    @pytest.mark.asyncio
    async def test_get_organization_projects_include_deleted(
        self, client: AsyncClient, auth_headers: dict, test_organization: dict
    ):
        """Test getting projects including deleted ones."""
        org_id = test_organization["id"]
        # Create project
        project_response = await client.post(
            f"{API_PREFIX}/projects",
            headers=auth_headers,
            json={
                "org_id": org_id,
                "name": "Deleted Project",
                "description": "Will be deleted",
            },
        )
        project_id = project_response.json()["id"]

        # Delete project
        await client.delete(f"{API_PREFIX}/projects/{project_id}", headers=auth_headers)

        # Get projects without deleted
        response = await client.get(
            f"{API_PREFIX}/projects/organizations/{org_id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "Deleted Project" not in [p["name"] for p in data]

        # Get projects with deleted
        response = await client.get(
            f"{API_PREFIX}/projects/organizations/{org_id}?include_deleted=true",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "Deleted Project" in [p["name"] for p in data]
