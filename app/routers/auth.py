from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.rate_limiter import limiter
from app.core.security import get_current_user, security
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    ForgotPasswordRequest,
    PasswordChangeRequest,
    PasswordResetRequest,
    RefreshRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=dict)
@limiter.limit("5/minute")
async def register(
    request: Request,
    user_data: UserCreate,
    session: AsyncSession = Depends(get_session),
):
    """
    Register a new user.
    """
    service = AuthService(session)
    result = await service.register(
        email=user_data.email,
        username=user_data.username,
        password=user_data.password,
        full_name=user_data.full_name,
    )
    return {"message": "User registered successfully", "user": result}


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
async def login(
    request: Request,
    login_data: UserLogin,
    session: AsyncSession = Depends(get_session),
):
    """
    Login with email and password.

    Returns access and refresh tokens.
    """
    service = AuthService(session)
    return await service.login(email=login_data.email, password=login_data.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, session: AsyncSession = Depends(get_session)):
    """
    Refresh access token using a valid refresh token.
    """
    service = AuthService(session)
    return await service.refresh(data.refresh_token)


@router.get("/logout", response_model=MessageResponse)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(get_session),
):
    """
    Logout and invalidate the current access token.

    The token is extracted from the Authorization: Bearer <token> header.
    """
    token = credentials.credentials
    service = AuthService(session)
    await service.logout(token)
    return {"message": "Logged out successfully"}


@router.post("/change-password", response_model=dict)
async def change_password(
    request: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Change user password.

    Requires current password for verification.
    """
    service = AuthService(session)
    return await service.change_password(
        user_id=current_user.id,
        current_password=request.current_password,
        new_password=request.new_password,
    )


@router.post("/forgot-password", response_model=dict)
@limiter.limit("3/minute")
async def forgot_password(
    request: Request,
    forgot_request: ForgotPasswordRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Request a password reset.
    """
    service = AuthService(session)
    return await service.forgot_password(forgot_request.email)


@router.post("/reset-password", response_model=dict)
@limiter.limit("3/minute")
async def reset_password(
    request: Request,
    reset_request: PasswordResetRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Reset password using a valid reset token.
    """
    service = AuthService(session)
    return await service.reset_password(
        email=reset_request.email,
        new_password=reset_request.new_password,
        token=reset_request.token,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """
    Get current authenticated user information.
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        last_login=current_user.last_login,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )


@router.put("/me", response_model=UserResponse)
async def update_current_user(
    username: Optional[str] = None,
    full_name: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Update current user profile.
    """
    user_repo = UserRepository(session)

    if username:
        existing = await user_repo.get_by_username(username)
        if existing and existing.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken"
            )

    update_data = {}
    if username:
        update_data["username"] = username
    if full_name is not None:
        update_data["full_name"] = full_name

    if update_data:
        user = await user_repo.update(current_user.id, **update_data)
    else:
        user = current_user

    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        last_login=user.last_login,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.delete("/me", response_model=MessageResponse)
async def deactivate_account(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Deactivate the current user account.
    """
    user_repo = UserRepository(session)
    await user_repo.update(current_user.id, is_active=False)
    return {"message": "Account deactivated successfully"}
