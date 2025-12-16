"""
Authentication Service
Business logic for user registration, login, and token management
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4

from ..lib.db import get_connection
from ..lib.errors import NotFoundError, ValidationError
from ..lib.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from ..lib.settings import get_settings

settings = get_settings()


class AuthService:
    """Service for authentication operations"""

    @staticmethod
    async def register_user(
        email: str,
        password: str,
        full_name: Optional[str] = None,
        target_job_role_slug: Optional[str] = None,
    ) -> dict:
        """
        Register a new user.

        Args:
            email: User's email
            password: Plain text password (will be hashed)
            full_name: Optional full name
            target_job_role_slug: Optional target job role slug

        Returns:
            Dict with user_id and email

        Raises:
            ValidationError: If email already exists
        """
        async with get_connection() as conn:
            # Check if email already exists
            existing = await conn.fetchrow(
                "SELECT id FROM users WHERE email = $1",
                email.lower(),
            )
            if existing:
                raise ValidationError("Email already registered")

            # Get target job role ID if provided
            target_role_id = None
            if target_job_role_slug:
                role = await conn.fetchrow(
                    "SELECT id FROM job_roles WHERE slug = $1",
                    target_job_role_slug,
                )
                if role:
                    target_role_id = role["id"]

            # Hash password and create user
            user_id = uuid4()
            password_hash = hash_password(password)

            await conn.execute(
                """
                INSERT INTO users (
                    id, email, password_hash, full_name, target_job_role_id
                ) VALUES ($1, $2, $3, $4, $5)
                """,
                user_id,
                email.lower(),
                password_hash,
                full_name,
                target_role_id,
            )

            return {
                "user_id": user_id,
                "email": email.lower(),
            }

    @staticmethod
    async def login_user(email: str, password: str) -> dict:
        """
        Authenticate a user and return tokens.

        Args:
            email: User's email
            password: Plain text password

        Returns:
            Dict with user info and tokens

        Raises:
            ValidationError: If credentials are invalid
        """
        async with get_connection() as conn:
            # Get user by email
            user = await conn.fetchrow(
                """
                SELECT
                    u.id, u.email, u.password_hash, u.full_name,
                    u.subscription_tier, u.is_active, u.created_at,
                    jr.name as target_job_role
                FROM users u
                LEFT JOIN job_roles jr ON u.target_job_role_id = jr.id
                WHERE u.email = $1
                """,
                email.lower(),
            )

            if not user:
                raise ValidationError("Invalid email or password")

            # Verify password
            if not verify_password(password, user["password_hash"]):
                raise ValidationError("Invalid email or password")

            # Check if account is active
            if not user["is_active"]:
                raise ValidationError("Account is deactivated")

            # Update last login
            await conn.execute(
                "UPDATE users SET last_login_at = NOW() WHERE id = $1",
                user["id"],
            )

            # Generate tokens
            access_token = create_access_token(user["id"], user["email"])
            refresh_token = create_refresh_token(user["id"])

            return {
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "full_name": user["full_name"],
                    "subscription_tier": user["subscription_tier"],
                    "target_job_role": user["target_job_role"],
                    "created_at": user["created_at"],
                },
                "tokens": {
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": settings.jwt_expiration_hours * 3600,
                },
            }

    @staticmethod
    async def refresh_tokens(refresh_token: str) -> dict:
        """
        Refresh access token using a valid refresh token.

        Args:
            refresh_token: Valid refresh token

        Returns:
            New access and refresh tokens

        Raises:
            ValidationError: If refresh token is invalid
        """
        # Decode refresh token
        payload = decode_refresh_token(refresh_token)
        if not payload:
            raise ValidationError("Invalid or expired refresh token")

        user_id = UUID(payload["sub"])

        # Get user info
        async with get_connection() as conn:
            user = await conn.fetchrow(
                "SELECT id, email, is_active FROM users WHERE id = $1",
                user_id,
            )

            if not user:
                raise ValidationError("User not found")

            if not user["is_active"]:
                raise ValidationError("Account is deactivated")

            # Generate new tokens
            access_token = create_access_token(user["id"], user["email"])
            new_refresh_token = create_refresh_token(user["id"])

            return {
                "access_token": access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
                "expires_in": settings.jwt_expiration_hours * 3600,
            }

    @staticmethod
    async def get_user_by_id(user_id: UUID) -> Optional[dict]:
        """Get user profile by ID"""
        async with get_connection() as conn:
            user = await conn.fetchrow(
                """
                SELECT
                    u.id, u.email, u.full_name, u.subscription_tier,
                    u.target_job_role_id, jr.name as target_job_role_name,
                    u.is_active, u.email_verified, u.created_at, u.last_login_at
                FROM users u
                LEFT JOIN job_roles jr ON u.target_job_role_id = jr.id
                WHERE u.id = $1
                """,
                user_id,
            )

            if not user:
                return None

            return {
                "id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"],
                "subscription_tier": user["subscription_tier"],
                "target_job_role_id": user["target_job_role_id"],
                "target_job_role_name": user["target_job_role_name"],
                "is_active": user["is_active"],
                "email_verified": user["email_verified"],
                "created_at": user["created_at"],
                "last_login_at": user["last_login_at"],
            }

    @staticmethod
    async def update_profile(
        user_id: UUID,
        full_name: Optional[str] = None,
        target_job_role_slug: Optional[str] = None,
    ) -> dict:
        """Update user profile"""
        async with get_connection() as conn:
            # Check user exists
            user = await conn.fetchrow(
                "SELECT id FROM users WHERE id = $1",
                user_id,
            )
            if not user:
                raise NotFoundError("User", str(user_id))

            updates = []
            params = [user_id]
            param_idx = 2

            if full_name is not None:
                updates.append(f"full_name = ${param_idx}")
                params.append(full_name)
                param_idx += 1

            if target_job_role_slug is not None:
                # Get role ID
                role = await conn.fetchrow(
                    "SELECT id FROM job_roles WHERE slug = $1",
                    target_job_role_slug,
                )
                if role:
                    updates.append(f"target_job_role_id = ${param_idx}")
                    params.append(role["id"])
                    param_idx += 1

            if updates:
                query = f"UPDATE users SET {', '.join(updates)} WHERE id = $1"
                await conn.execute(query, *params)

            return await AuthService.get_user_by_id(user_id)

    @staticmethod
    async def change_password(
        user_id: UUID,
        current_password: str,
        new_password: str,
    ) -> bool:
        """Change user password"""
        async with get_connection() as conn:
            # Get current password hash
            user = await conn.fetchrow(
                "SELECT password_hash FROM users WHERE id = $1",
                user_id,
            )
            if not user:
                raise NotFoundError("User", str(user_id))

            # Verify current password
            if not verify_password(current_password, user["password_hash"]):
                raise ValidationError("Current password is incorrect")

            # Hash and update new password
            new_hash = hash_password(new_password)
            await conn.execute(
                "UPDATE users SET password_hash = $2 WHERE id = $1",
                user_id,
                new_hash,
            )

            return True
