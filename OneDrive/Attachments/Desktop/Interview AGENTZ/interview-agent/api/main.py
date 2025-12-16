"""
Interview Agent API
FastAPI application for generating and managing mock interviews
"""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from .lib.db import close_pool, get_stats, health_check, init_pool
from .lib.errors import (
    APIError,
    api_error_handler,
    generic_exception_handler,
    http_exception_handler,
)
from .lib.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - startup and shutdown"""
    # Startup
    print("[API] Starting Interview Agent API...")
    try:
        await init_pool()
        print("[API] Database pool initialized")
    except Exception as e:
        print(f"[API] Database connection failed: {e}")

    yield

    # Shutdown
    print("[API] Shutting down...")
    await close_pool()
    print("[API] Database pool closed")


# Create FastAPI application
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered mock interview platform that generates realistic interview sessions",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)


# ======================
# Health & Info Endpoints
# ======================


@app.get("/", tags=["Health"])
async def root():
    """API root - basic info"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    """Health check endpoint"""
    db_health = await health_check()
    return {
        "api": "healthy",
        "database": db_health,
    }


@app.get("/stats", tags=["Health"])
async def stats():
    """Database statistics"""
    db_stats = await get_stats()
    return {
        "database": db_stats,
    }


# ======================
# API Info
# ======================


@app.get("/api/info", tags=["Info"])
async def api_info():
    """API information and available endpoints"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "endpoints": {
            "health": {
                "GET /": "API root",
                "GET /health": "Health check",
                "GET /stats": "Database statistics",
            },
            "interviews": {
                "GET /api/roles": "List available job roles",
                "GET /api/levels": "List available career levels",
                "POST /api/interview/generate": "Generate interview session",
                "GET /api/interview/{session_id}": "Get interview session",
            },
            "responses": {
                "POST /api/interview/{session_id}/respond": "Submit response to question",
                "POST /api/interview/{session_id}/score": "Score response with dimensions",
                "GET /api/interview/{session_id}/responses": "Get all responses for session",
                "GET /api/response/{response_id}": "Get single response with scores",
            },
            "auth": {
                "POST /api/auth/register": "Register new user",
                "POST /api/auth/login": "Login user",
            },
        },
    }


# ======================
# Import and include routers
# ======================

from .routes import auth, interview, response, frontend

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(interview.router, prefix="/api", tags=["Interview"])
app.include_router(response.router, prefix="/api", tags=["Response"])
app.include_router(frontend.router, prefix="/api/v2", tags=["Frontend API"])

# Placeholder - more routes will be added in subsequent steps
# from .routes import voice
# app.include_router(voice.router, prefix="/api/voice", tags=["Voice"])


# ======================
# Serve Frontend
# ======================

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"


@app.get("/app", tags=["Frontend"])
async def serve_frontend():
    """Serve the interview agent frontend application."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/app/{path:path}", tags=["Frontend"])
async def serve_frontend_assets(path: str):
    """Serve frontend static assets."""
    file_path = FRONTEND_DIR / path
    if file_path.exists() and file_path.is_file():
        return FileResponse(file_path)
    # Default to index.html for SPA routing
    return FileResponse(FRONTEND_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
