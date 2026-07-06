import secrets
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis_client import redis_client
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repo import UserRepository
from app.tasks.email_tasks import send_password_reset_email


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def register(
        self, email: str, username: str, password: str, full_name: str = None
    ) -> dict:
        # Check if email exists
        existing = await self.user_repo.get_by_email(email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # Check if username exists
        existing_username = await self.user_repo.get_by_username(username)
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken"
            )

        # Hash password and create user
        hashed = hash_password(password)
        user = await self.user_repo.create(
            email=email,
            username=username,
            hashed_password=hashed,
            full_name=full_name,
            is_active=True,
        )

        return {"id": user.id, "email": user.email, "username": user.username}

    async def login(self, email: str, password: str) -> dict:
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated",
            )

        # Update last login
        user.last_login = datetime.now(timezone.utc)
        await self.user_repo.update(user.id, last_login=user.last_login)

        # Create tokens
        access_token = create_access_token({"sub": str(user.id)})
        refresh_token = create_refresh_token({"sub": str(user.id)})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        # Check if token is blacklisted
        if await redis_client.get(f"blacklist:{refresh_token}"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Token revoked"
            )

        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
            )

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token"
            )

        user = await self.user_repo.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is deactivated",
            )

        # Generate new tokens
        new_access = create_access_token({"sub": str(user.id)})
        new_refresh = create_refresh_token({"sub": str(user.id)})

        # Blacklist old refresh token
        await redis_client.set(
            name=f"blacklist:{refresh_token}",
            ex=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
            value="revoked",
        )

        return {
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }

    async def logout(self, token: str) -> None:
        payload = decode_token(token)
        if not payload:
            return

        exp = payload.get("exp")
        if exp:
            ttl = exp - int(datetime.now(timezone.utc).timestamp())
            if ttl > 0:
                await redis_client.set(
                    name=f"blacklist:{token}", ex=ttl, value="revoked"
                )

    async def change_password(
        self, user_id: uuid.UUID, current_password: str, new_password: str
    ) -> dict:
        user = await self.user_repo.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        if not verify_password(current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )

        hashed = hash_password(new_password)
        await self.user_repo.update(user_id, hashed_password=hashed)

        return {"message": "Password changed successfully"}

    async def reset_password(self, email: str, new_password: str, token: str) -> dict:
        stored_email = await redis_client.get(f"password_reset:{token}")
        if not stored_email or stored_email != email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token",
            )

        user = await self.user_repo.get_by_email(email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        hashed = hash_password(new_password)
        await self.user_repo.update(user.id, hashed_password=hashed)
        await redis_client.delete(f"password_reset:{token}")

        return {"message": "Password reset successfully"}

    async def forgot_password(self, email: str) -> dict:
        user = await self.user_repo.get_by_email(email)
        if not user:
            # Avoid user enumeration
            return {
                "message": "If the email exists, a password reset link has been sent"
            }

        token = secrets.token_urlsafe(32)
        await redis_client.set(name=f"password_reset:{token}", ex=3600, value=email)

        send_password_reset_email.delay(email, token)
        return {"message": "If the email exists, a password reset link has been sent"}
