import logging
from typing import Any, Dict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.database import async_engine
from app.core.redis_client import redis_client

logger = logging.getLogger(__name__)


class HealthService:
    """Service for checking system health and dependencies."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def check_database(self) -> Dict[str, Any]:
        """
        Check database connectivity and health.

        Returns:
            Dict with status, and error if any
        """
        result = {"status": "connected", "error": None}

        try:
            # Test basic query
            await self.session.execute(text("SELECT 1"))

            # Test async engine connectivity
            async with async_engine.connect() as conn:
                await conn.execute(text("SELECT 1"))

        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            logger.error(f"Database health check failed: {e}")

        return result

    async def check_redis(self) -> Dict[str, Any]:
        """
        Check Redis connectivity and health.

        Returns:
            Dict with status, and error if any
        """
        result = {"status": "connected", "error": None}

        try:
            # Check basic connectivity
            await redis_client.ping()

            # Test read/write operations
            test_key = "health_check"
            test_value = "ok"
            await redis_client.set(test_key, test_value, ex=5)
            value = await redis_client.get(test_key)

            if value != test_value:
                result["status"] = "error"
                result["error"] = "Redis read/write failed"

        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            logger.error(f"Redis health check failed: {e}")

        return result

    async def check_celery(self) -> Dict[str, Any]:
        """
        Check Celery connectivity and workers.

        Returns:
            Dict with status, workers count, and error if any
        """
        result = {"status": "unknown", "workers": 0, "error": None}

        try:
            # Send a ping to Celery workers
            ping_result = celery_app.control.ping(timeout=1.0)

            if ping_result:
                result["status"] = "available"
                result["workers"] = len(ping_result)
            else:
                result["status"] = "no_workers"

        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            logger.error(f"Celery health check failed: {e}")

        return result

    async def get_full_health_status(self) -> Dict[str, Any]:
        """
        Get comprehensive health status of all dependencies.

        Returns:
            Dict with overall status and individual component statuses
        """
        db_status = await self.check_database()
        redis_status = await self.check_redis()
        celery_status = await self.check_celery()

        # Determine overall status
        all_ok = (
            db_status["status"] == "connected" and redis_status["status"] == "connected"
        )

        if all_ok:
            overall_status = "ok"
        elif (
            db_status["status"] == "connected" or redis_status["status"] == "connected"
        ):
            overall_status = "degraded"
        else:
            overall_status = "unhealthy"

        return {
            "status": overall_status,
            "database": db_status,
            "redis": redis_status,
            "celery": celery_status,
        }

    async def get_dependency_status(self) -> Dict[str, Any]:
        """
        Get detailed dependency status with configuration info.

        Returns:
            Dict with detailed status of each dependency
        """
        from app.core.config import settings

        db_status = await self.check_database()
        redis_status = await self.check_redis()
        celery_status = await self.check_celery()

        # Build dependency info
        dependencies = {
            "database": {
                "status": db_status["status"],
                "type": "postgresql",
                "url": settings.DATABASE_URL.split("@")[-1]
                if "@" in settings.DATABASE_URL
                else "configured",
                "error": db_status.get("error"),
            },
            "redis": {
                "status": redis_status["status"],
                "type": "redis",
                "url": settings.REDIS_URL.split("@")[-1]
                if "@" in settings.REDIS_URL
                else "configured",
                "error": redis_status.get("error"),
            },
            "celery": {
                "status": celery_status["status"],
                "broker": settings.CELERY_BROKER_URL.split("@")[-1]
                if "@" in settings.CELERY_BROKER_URL
                else "configured",
                "workers": celery_status.get("workers", 0),
                "error": celery_status.get("error"),
            },
        }

        return dependencies

    async def is_ready(self) -> bool:
        """
        Check if the service is ready to accept traffic.

        Returns:
            True if database and Redis are available
        """
        db_status = await self.check_database()
        redis_status = await self.check_redis()

        return (
            db_status["status"] == "connected" and redis_status["status"] == "connected"
        )

    async def get_version_info(self) -> Dict[str, Any]:
        """
        Get application version and environment information.

        Returns:
            Dict with version and environment details
        """
        from datetime import datetime

        from app.core.config import settings

        return {
            "app_name": settings.APP_NAME,
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "timestamp": datetime.now().isoformat(),
        }
