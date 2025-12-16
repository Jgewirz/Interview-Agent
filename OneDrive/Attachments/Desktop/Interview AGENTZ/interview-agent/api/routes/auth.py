"""
Authentication Routes
Endpoints for user registration, login, and profile management
"""

from fastapi import APIRouter, Depends, HTTPException

from ..lib.dependencies import get_current_user
from ..lib.errors import NotFoundError, ValidationError
from ..models.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UpdateProfileRequest,
    UserInfo,
    UserProfile,
)
from ..services.auth_service import AuthService

router = APIRouter()


# ======================
# Registration
# ======================


@router.post("/register", response_model=RegisterResponse)
async def register(request: RegisterRequest):
    """
    Register a new user account.

    - Email must be unique
    - Password must be at least 8 characters
    - Optionally specify target job role for interview practice
    """
    try:
        result = await AuthService.register_user(
            email=request.email,
            password=request.password,
            full_name=request.full_name,
            target_job_role_slug=request.target_job_role_slug,
        )

        return RegisterResponse(
            success=True,
            user_id=result["user_id"],
            email=result["email"],
            message="Registration successful",
        )

    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ======================
# Login
# ======================


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """
    Login with email and password.

    Returns:
    - User info
    - Access token (JWT, expires in 24 hours)
    - Refresh token (JWT, expires in 7 days)
    """
    try:
        result = await AuthService.login_user(
            email=request.email,
            password=request.password,
        )

        return LoginResponse(
            success=True,
            user=UserInfo(**result["user"]),
            tokens=TokenResponse(**result["tokens"]),
            message="Login successful",
        )

    except ValidationError as e:
        raise HTTPException(status_code=401, detail=str(e))


# ======================
# Token Refresh
# ======================


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest):
    """
    Refresh access token using a valid refresh token.

    Use this when the access token expires to get new tokens
    without requiring the user to log in again.
    """
    try:
        result = await AuthService.refresh_tokens(request.refresh_token)
        return TokenResponse(**result)

    except ValidationError as e:
        raise HTTPException(status_code=401, detail=str(e))


# ======================
# User Profile
# ======================


@router.get("/me", response_model=UserProfile)
async def get_profile(user: dict = Depends(get_current_user)):
    """
    Get current user's profile.

    Requires authentication (Bearer token).
    """
    return UserProfile(**user)


@router.patch("/me", response_model=UserProfile)
async def update_profile(
    request: UpdateProfileRequest,
    user: dict = Depends(get_current_user),
):
    """
    Update current user's profile.

    Requires authentication (Bearer token).
    """
    try:
        updated = await AuthService.update_profile(
            user_id=user["id"],
            full_name=request.full_name,
            target_job_role_slug=request.target_job_role_slug,
        )
        return UserProfile(**updated)

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ======================
# Password Management
# ======================


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    user: dict = Depends(get_current_user),
):
    """
    Change current user's password.

    Requires authentication (Bearer token).
    """
    try:
        await AuthService.change_password(
            user_id=user["id"],
            current_password=request.current_password,
            new_password=request.new_password,
        )

        return {
            "success": True,
            "message": "Password changed successfully",
        }

    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
