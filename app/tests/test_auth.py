import uuid

import pytest
from httpx import AsyncClient

from .conftest import API_PREFIX


class TestAuth:
    """Test authentication endpoints."""

    @pytest.mark.asyncio
    async def test_register_success(self, client: AsyncClient):
        """Test successful user registration."""
        unique_id = str(uuid.uuid4())[:8]
        user_data = {
            "email": f"newuser_{unique_id}@example.com",
            "username": f"newuser_{unique_id}",
            "password": "securepass123",
            "full_name": "New User",
        }
        response = await client.post(f"{API_PREFIX}/auth/register", json=user_data)
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "User registered successfully"
        assert data["user"]["email"] == user_data["email"]
        assert data["user"]["username"] == user_data["username"]
        assert "id" in data["user"]

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, client: AsyncClient, test_user: dict):
        """Test registration with duplicate email."""
        user_data = {
            "email": test_user["email"],
            "username": "differentuser",
            "password": "securepass123",
        }
        response = await client.post(f"{API_PREFIX}/auth/register", json=user_data)
        assert response.status_code == 400
        assert "Email already registered" in response.text

    @pytest.mark.asyncio
    async def test_register_duplicate_username(
        self, client: AsyncClient, test_user: dict
    ):
        """Test registration with duplicate username."""
        user_data = {
            "email": "different@example.com",
            "username": test_user["username"],
            "password": "securepass123",
        }
        response = await client.post(f"{API_PREFIX}/auth/register", json=user_data)
        assert response.status_code == 400
        assert "Username already taken" in response.text

    @pytest.mark.asyncio
    async def test_login_success(self, client: AsyncClient, test_user: dict):
        """Test successful login."""
        response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(
        self, client: AsyncClient, test_user: dict
    ):
        """Test login with invalid credentials."""
        response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": "wrongpassword"},
        )
        assert response.status_code == 401
        assert "Invalid credentials" in response.text

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, client: AsyncClient):
        """Test login with non-existent user."""
        response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": "nonexistent@example.com", "password": "somepassword"},
        )
        assert response.status_code == 401
        assert "Invalid credentials" in response.text

    @pytest.mark.asyncio
    async def test_refresh_token(self, client: AsyncClient, test_user: dict):
        """Test token refresh."""
        # First login to get refresh token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        refresh_token = login_data.get("refresh_token")
        assert refresh_token is not None, "No refresh token in response"

        # Refresh the token
        response = await client.post(
            f"{API_PREFIX}/auth/refresh", json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_me_endpoint(self, client: AsyncClient, test_user: dict):
        """Test getting current user info."""
        # Login to get token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        headers = {"Authorization": f"Bearer {login_data['access_token']}"}

        response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user["email"]
        assert data["username"] == test_user["username"]
        assert data["full_name"] == test_user["full_name"]
        assert "id" in data

    @pytest.mark.asyncio
    async def test_me_unauthorized(self, client: AsyncClient):
        """Test getting user info without token."""
        response = await client.get(f"{API_PREFIX}/auth/me")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_logout(self, client: AsyncClient, test_user: dict):
        """Test logout."""
        # Login to get token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        headers = {"Authorization": f"Bearer {login_data['access_token']}"}

        # Logout
        response = await client.get(f"{API_PREFIX}/auth/logout", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "Logged out successfully" in data.get("message", "")

        # Verify token is invalidated
        me_response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
        assert me_response.status_code in [401, 403]

    @pytest.mark.asyncio
    async def test_logout_then_access_protected(
        self, client: AsyncClient, test_user: dict
    ):
        """Test accessing protected endpoint after logout."""
        # Login to get token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        headers = {"Authorization": f"Bearer {login_data['access_token']}"}

        # Logout
        logout_response = await client.get(f"{API_PREFIX}/auth/logout", headers=headers)
        assert logout_response.status_code == 200

        # Try to access protected endpoint
        response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
        assert response.status_code in [401, 403]

    @pytest.mark.asyncio
    async def test_change_password(self, client: AsyncClient, test_user: dict):
        """Test password change."""
        # Login to get token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        headers = {"Authorization": f"Bearer {login_data['access_token']}"}

        # Change password
        response = await client.post(
            f"{API_PREFIX}/auth/change-password",
            headers=headers,
            json={
                "current_password": test_user["password"],
                "new_password": "newpassword123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "Password changed successfully" in data.get("message", "")

        # Login with new password
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": "newpassword123"},
        )
        assert login_response.status_code == 200

    @pytest.mark.asyncio
    async def test_change_password_wrong_current(
        self, client: AsyncClient, test_user: dict
    ):
        """Test password change with wrong current password."""
        # Login to get token
        login_response = await client.post(
            f"{API_PREFIX}/auth/login",
            json={"email": test_user["email"], "password": test_user["password"]},
        )
        assert login_response.status_code == 200
        login_data = login_response.json()
        headers = {"Authorization": f"Bearer {login_data['access_token']}"}

        response = await client.post(
            f"{API_PREFIX}/auth/change-password",
            headers=headers,
            json={
                "current_password": "wrongpassword",
                "new_password": "newpassword123",
            },
        )
        assert response.status_code == 400
        assert "Current password is incorrect" in response.text

    @pytest.mark.asyncio
    async def test_rate_limiting_register(self, client: AsyncClient):
        """Test rate limiting on register endpoint."""
        # Rate limiting is disabled in tests
        # So this just tests that multiple registrations work
        for i in range(3):
            unique_id = str(uuid.uuid4())[:8]
            response = await client.post(
                f"{API_PREFIX}/auth/register",
                json={
                    "email": f"rate{i}_{unique_id}@example.com",
                    "username": f"rateuser{i}_{unique_id}",
                    "password": "securepass123",
                },
            )
            assert response.status_code == 200, (
                f"Failed on attempt {i}: {response.text}"
            )
