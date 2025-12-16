"""
API Library modules
"""

from .db import close_pool, get_connection, get_pool, health_check, init_pool
from .errors import (
    APIError,
    AuthenticationError,
    AuthorizationError,
    DatabaseError,
    InsufficientCoverageError,
    NotFoundError,
    ValidationError,
)
from .settings import Settings, get_settings

__all__ = [
    # Database
    "init_pool",
    "close_pool",
    "get_pool",
    "get_connection",
    "health_check",
    # Settings
    "Settings",
    "get_settings",
    # Errors
    "APIError",
    "NotFoundError",
    "ValidationError",
    "DatabaseError",
    "InsufficientCoverageError",
    "AuthenticationError",
    "AuthorizationError",
]
