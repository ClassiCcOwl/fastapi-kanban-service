import pytest
from httpx import AsyncClient

from .conftest import API_PREFIX


class TestOrganizations:
    """Test organization endpoints."""

    @pytest.mark.asyncio
    async def test_create_organization(self, client: AsyncClient, auth_headers: dict):
        """Test creating an organization."""
        org_data = {"name": "Test Organization", "description": "A test organization"}
        response = await client.post(
            f"{API_PREFIX}/organizations", headers=auth_headers, json=org_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == org_data["name"]
        assert data["description"] == org_data["description"]
        assert "id" in data
        assert "owner_id" in data

    @pytest.mark.asyncio
    async def test_create_organization_duplicate_name(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test creating an organization with duplicate name."""
        org_data = {"name": "Test Organization", "description": "A test organization"}
        # Create first org
        await client.post(
            f"{API_PREFIX}/organizations", headers=auth_headers, json=org_data
        )
        # Try to create second with same name
        response = await client.post(
            f"{API_PREFIX}/organizations", headers=auth_headers, json=org_data
        )
        assert response.status_code == 400
        assert "Organization name already taken" in response.text

    @pytest.mark.asyncio
    async def test_get_user_organizations(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test getting user's organizations."""
        # Create two organizations
        org1 = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Org 1", "description": "First org"},
        )
        org2 = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Org 2", "description": "Second org"},
        )

        response = await client.get(f"{API_PREFIX}/organizations", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2
        org_names = [org["name"] for org in data]
        assert "Org 1" in org_names
        assert "Org 2" in org_names

    @pytest.mark.asyncio
    async def test_get_organization(self, client: AsyncClient, auth_headers: dict):
        """Test getting a specific organization."""
        # Create org
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Get Org Test", "description": "Test description"},
        )
        org_id = org_response.json()["id"]

        # Get org
        response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Get Org Test"
        assert data["description"] == "Test description"
        assert data["id"] == org_id

    @pytest.mark.asyncio
    async def test_get_organization_not_found(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test getting non-existent organization."""
        response = await client.get(
            f"{API_PREFIX}/organizations/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
        )
        assert response.status_code == 404
        assert "Organization not found" in response.text

    @pytest.mark.asyncio
    async def test_update_organization(self, client: AsyncClient, auth_headers: dict):
        """Test updating an organization."""
        # Create org
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Update Test", "description": "Original description"},
        )
        org_id = org_response.json()["id"]

        # Update org
        response = await client.put(
            f"{API_PREFIX}/organizations/{org_id}",
            headers=auth_headers,
            json={"name": "Updated Name", "description": "Updated description"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["description"] == "Updated description"

    @pytest.mark.asyncio
    async def test_get_organization_members(
        self, client: AsyncClient, auth_headers: dict
    ):
        """Test getting organization members."""
        # Create org
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Members Test", "description": "Test members"},
        )
        org_id = org_response.json()["id"]

        # Get members
        response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}/members", headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1  # Owner is a member
        assert data[0]["role"] == "owner"

    @pytest.mark.asyncio
    async def test_delete_organization(self, client: AsyncClient, auth_headers: dict):
        """Test soft deleting an organization."""
        # Create org
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Delete Test", "description": "To be deleted"},
        )
        assert org_response.status_code == 200
        org_data = org_response.json()
        org_id = org_data["id"]

        # Get the org to verify it exists and deleted_at is None
        get_response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        assert get_response.json().get("deleted_at") is None

        # Delete org (soft delete)
        response = await client.delete(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert response.status_code == 200
        assert "Organization deleted successfully" in response.json().get("message", "")

        # Get deleted org - should still return 200 but with deleted_at populated
        get_response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["deleted_at"] is not None, (
            "deleted_at should be set for soft-deleted org"
        )
        assert data["name"] == "Delete Test"

        # Verify org does NOT appear in list (list should exclude soft-deleted)
        list_response = await client.get(
            f"{API_PREFIX}/organizations", headers=auth_headers
        )
        assert list_response.status_code == 200
        orgs = list_response.json()
        org_ids = [org["id"] for org in orgs]
        assert org_id not in org_ids, "Soft-deleted org should not appear in list"

    @pytest.mark.asyncio
    async def test_restore_organization(self, client: AsyncClient, auth_headers: dict):
        """Test restoring a soft-deleted organization."""
        # Create org
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Restore Test", "description": "To be restored"},
        )
        assert org_response.status_code == 200
        org_data = org_response.json()
        org_id = org_data["id"]

        # Delete org (soft delete)
        delete_response = await client.delete(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert delete_response.status_code == 200

        # Verify deleted_at is set
        get_response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        assert get_response.json().get("deleted_at") is not None

        # Restore org
        restore_response = await client.post(
            f"{API_PREFIX}/organizations/{org_id}/restore", headers=auth_headers
        )
        assert restore_response.status_code == 200
        assert "Organization restored successfully" in restore_response.json().get(
            "message", ""
        )

        # Get restored org - deleted_at should be None again
        get_response = await client.get(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers
        )
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["deleted_at"] is None, "deleted_at should be None after restore"
        assert data["name"] == "Restore Test"

        # Verify org appears in list again
        list_response = await client.get(
            f"{API_PREFIX}/organizations", headers=auth_headers
        )
        assert list_response.status_code == 200
        orgs = list_response.json()
        org_ids = [org["id"] for org in orgs]
        assert org_id in org_ids, "Restored org should appear in list"

    @pytest.mark.asyncio
    async def test_delete_organization_not_owner(
        self, client: AsyncClient, auth_headers: dict, auth_headers2: dict
    ):
        """Test deleting an organization as non-owner."""
        # Create org with user1
        org_response = await client.post(
            f"{API_PREFIX}/organizations",
            headers=auth_headers,
            json={"name": "Delete Perm Test", "description": "Permission test"},
        )
        org_id = org_response.json()["id"]

        # Try to delete with user2 (not owner)
        response = await client.delete(
            f"{API_PREFIX}/organizations/{org_id}", headers=auth_headers2
        )
        assert response.status_code == 403
        assert "Only the owner can delete the organization" in response.text
