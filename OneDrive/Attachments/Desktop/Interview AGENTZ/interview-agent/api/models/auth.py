"""
Authentication Models (Pydantic schemas)
Request/Response models for auth endpoints
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ======================
# Register Models
# ======================


class RegisterRequest(BaseModel):
    """Request to register a new user"""

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, description="Password (min 8 characters)")
    full_name: Optional[str] = Field(None, description="User's full name")
    target_job_role_slug: Optional[str] = Field(
        None, description="Target job role slug for interview practice"
    )


class RegisterResponse(BaseModel):
    """Response after successful registration"""

    success: bool
    user_id: UUID
    email: str
    message: str = "Registration successful"


# ======================
# Login Models
# ======================


class LoginRequest(BaseModel):
    """Request to login"""

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")


class TokenResponse(BaseModel):
    """Response with JWT tokens"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Access token expiration in seconds")


class LoginResponse(BaseModel):
    """Response after successful login"""

    success: bool
    user: "UserInfo"
    tokens: TokenResponse
    message: str = "Login successful"


# ======================
# User Models
# ======================


class UserInfo(BaseModel):
    """Basic user information"""

    id: UUID
    email: str
    full_name: Optional[str] = None
    subscription_tier: str = "free"
    target_job_role: Optional[str] = None
    created_at: datetime


class UserProfile(BaseModel):
    """Full user profile"""

    id: UUID
    email: str
    full_name: Optional[str] = None
    subscription_tier: str
    target_job_role_id: Optional[UUID] = None
    target_job_role_name: Optional[str] = None
    is_active: bool
    email_verified: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None


class UpdateProfileRequest(BaseModel):
    """Request to update user profile"""

    full_name: Optional[str] = Field(None, description="Update full name")
    target_job_role_slug: Optional[str] = Field(None, description="Update target job role")


# ======================
# Token Refresh Models
# ======================


class RefreshTokenRequest(BaseModel):
    """Request to refresh access token"""

    refresh_token: str = Field(..., description="Valid refresh token")


# ======================
# Password Models
# ======================


class ChangePasswordRequest(BaseModel):
    """Request to change password"""

    current_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password (min 8 chars)")


# Forward reference update
LoginResponse.model_rebuild()
