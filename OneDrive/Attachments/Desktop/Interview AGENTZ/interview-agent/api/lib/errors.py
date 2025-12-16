"""
Custom Error Handlers and Exceptions
Standardized error responses for the API
"""

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


class APIError(Exception):
    """Base API error"""

    def __init__(self, message: str, status_code: int = 400, details: dict = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundError(APIError):
    """Resource not found"""

    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} not found: {identifier}",
            status_code=404,
            details={"resource": resource, "identifier": identifier},
        )


class ValidationError(APIError):
    """Input validation error"""

    def __init__(self, message: str, field: str = None):
        super().__init__(
            message=message,
            status_code=422,
            details={"field": field} if field else {},
        )


class DatabaseError(APIError):
    """Database operation error"""

    def __init__(self, message: str = "Database operation failed"):
        super().__init__(
            message=message,
            status_code=500,
            details={"type": "database_error"},
        )


class InsufficientCoverageError(APIError):
    """Not enough questions in database for the request"""

    def __init__(self, missing_areas: list[str], suggestions: list[str]):
        super().__init__(
            message="Insufficient question coverage in database",
            status_code=422,
            details={
                "missing_areas": missing_areas,
                "suggestions": suggestions,
            },
        )


class AuthenticationError(APIError):
    """Authentication failed"""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(
            message=message,
            status_code=401,
            details={"type": "authentication_error"},
        )


class AuthorizationError(APIError):
    """Authorization failed"""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(
            message=message,
            status_code=403,
            details={"type": "authorization_error"},
        )


async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    """Handle APIError exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.message,
            "details": exc.details,
        },
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle FastAPI HTTPException"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "details": {},
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions"""
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "details": {"type": type(exc).__name__},
        },
    )
