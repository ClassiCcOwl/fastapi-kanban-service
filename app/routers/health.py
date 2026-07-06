from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.schemas.health import HealthResponse
from app.services.health_service import HealthService

router = APIRouter(prefix="/health", tags=["Health"])


def get_health_service(session: AsyncSession = Depends(get_session)) -> HealthService:
    """Dependency injection for HealthService."""
    return HealthService(session)


@router.get("", response_model=HealthResponse)
async def health_check(health_service: HealthService = Depends(get_health_service)):
    """
    Comprehensive health check endpoint.

    Checks:
    - Database connection
    - Redis connection
    - Application status
    """
    status_data = await health_service.get_full_health_status()

    return HealthResponse(
        status=status_data["status"],
        db=status_data["database"]["status"] == "connected",
        redis=status_data["redis"]["status"] == "connected",
    )


@router.get("/readiness")
async def readiness_check(health_service: HealthService = Depends(get_health_service)):
    """
    Readiness probe for container orchestration.

    Returns 200 when the service is ready to accept traffic.
    """
    is_ready = await health_service.is_ready()

    if not is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Service not ready"
        )

    return {"status": "ready"}


@router.get("/liveness")
async def liveness_check():
    """
    Liveness probe for container orchestration.

    Returns 200 when the service is running.
    """
    return {"status": "alive", "timestamp": datetime.now().isoformat()}


@router.get("/version")
async def version_info(health_service: HealthService = Depends(get_health_service)):
    """
    Get application version and environment information.
    """
    return await health_service.get_version_info()


@router.get("/dependencies")
async def dependency_status(
    health_service: HealthService = Depends(get_health_service),
):
    """
    Detailed status of all dependencies.
    """
    return await health_service.get_dependency_status()


@router.get("/ready")
async def ready_check():
    """
    Simple ready check for load balancers.
    """
    return {"ready": True}


@router.get("/ping")
async def ping():
    """
    Simple ping endpoint for basic connectivity testing.
    """
    return {"pong": True}
