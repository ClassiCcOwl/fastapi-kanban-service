import asyncio
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlmodel import SQLModel

from app.core.config import settings
from app.core.database import get_session
from app.core.rate_limiter import limiter
from app.main import app

# Disable rate limiting for tests
limiter.enabled = False

# Get the API prefix from app configuration
API_PREFIX = getattr(settings, "API_PREFIX", "/api/v1")

# Test database URL
TEST_DATABASE_URL = settings.DATABASE_URL + "_test"


async def create_test_database():
    """Create the test database if it doesn't exist."""
    base_url = settings.DATABASE_URL.rsplit("/", 1)[0] + "/postgres"
    default_engine = create_async_engine(base_url, echo=False)

    try:
        async with default_engine.connect() as conn:
            result = await conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = 'team_task_board_test'")
            )
            exists = result.scalar() is not None

            if not exists:
                await conn.execute(text("COMMIT"))
                await conn.execute(text("CREATE DATABASE team_task_board_test"))
                print("✅ Test database 'team_task_board_test' created")
            else:
                print("✅ Test database 'team_task_board_test' already exists")
    except Exception as e:
        print(f"⚠️ Failed to create test database: {e}")
        pass
    finally:
        await default_engine.dispose()


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for each test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine() -> AsyncGenerator:
    """Create a session-scoped async engine bound to the session event loop."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
    )
    yield engine
    await engine.dispose()


# Run database setup once per test session
@pytest_asyncio.fixture(scope="session")
async def setup_database(test_engine):
    """Create tables before tests and drop them after."""
    await create_test_database()
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine, setup_database) -> AsyncGenerator[AsyncSession, None]:
    """Provide a clean, transaction-rolled-back database session per test function."""
    connection = await test_engine.connect()
    transaction = await connection.begin()

    # Bind the session to the specific connection handling the active transaction
    session = AsyncSession(bind=connection, expire_on_commit=False)

    yield session

    await session.close()
    await transaction.rollback()
    await connection.close()


@pytest_asyncio.fixture(scope="function")
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with overridden database session."""

    # Inject the identical function-level session into FastAPI's dependency injection
    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user_data() -> dict:
    """Generate unique test user data without making API calls."""
    unique_id = str(uuid.uuid4())[:8]
    return {
        "email": f"test_{unique_id}@example.com",
        "username": f"testuser_{unique_id}",
        "password": "testpass123",
        "full_name": "Test User",
    }


@pytest.fixture(scope="function")
def test_user_data2() -> dict:
    """Generate a second unique test user data."""
    unique_id = str(uuid.uuid4())[:8]
    return {
        "email": f"test2_{unique_id}@example.com",
        "username": f"testuser2_{unique_id}",
        "password": "testpass123",
        "full_name": "Test User 2",
    }


@pytest_asyncio.fixture(scope="function")
async def test_user(client: AsyncClient, test_user_data: dict) -> dict:
    """Create a test user and return user data."""
    response = await client.post(f"{API_PREFIX}/auth/register", json=test_user_data)
    assert response.status_code == 200, f"Registration failed: {response.text}"
    return test_user_data


@pytest_asyncio.fixture(scope="function")
async def test_user2(client: AsyncClient, test_user_data2: dict) -> dict:
    """Create a second test user."""
    response = await client.post(f"{API_PREFIX}/auth/register", json=test_user_data2)
    assert response.status_code == 200, f"Registration failed: {response.text}"
    return test_user_data2


@pytest_asyncio.fixture(scope="function")
async def auth_headers(client: AsyncClient, test_user: dict) -> dict:
    """Login and return authorization headers."""
    response = await client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": test_user["email"], "password": test_user["password"]},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    assert "access_token" in data, "No access token in response"
    return {"Authorization": f"Bearer {data['access_token']}"}


@pytest_asyncio.fixture(scope="function")
async def auth_headers2(client: AsyncClient, test_user2: dict) -> dict:
    """Login as second user and return authorization headers."""
    response = await client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": test_user2["email"], "password": test_user2["password"]},
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    return {"Authorization": f"Bearer {data['access_token']}"}
