"""
Database Connection Pool for Neon PostgreSQL
Provides async connection management for FastAPI
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Global connection pool
_pool: asyncpg.Pool | None = None


async def init_pool() -> asyncpg.Pool:
    """Initialize the connection pool"""
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            DATABASE_URL,
            min_size=2,
            max_size=10,
            command_timeout=60,
        )
    return _pool


async def close_pool() -> None:
    """Close the connection pool"""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def get_pool() -> asyncpg.Pool:
    """Get the connection pool, initializing if needed"""
    global _pool
    if _pool is None:
        _pool = await init_pool()
    return _pool


@asynccontextmanager
async def get_connection() -> AsyncGenerator[asyncpg.Connection, None]:
    """Get a database connection from the pool"""
    pool = await get_pool()
    async with pool.acquire() as conn:
        yield conn


async def health_check() -> dict:
    """Check database connectivity"""
    try:
        pool = await get_pool()
        async with pool.acquire() as conn:
            result = await conn.fetchval("SELECT 1")
            return {"status": "healthy", "database": "connected", "result": result}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}


async def get_stats() -> dict:
    """Get database statistics"""
    try:
        async with get_connection() as conn:
            questions = await conn.fetchval("SELECT COUNT(*) FROM questions")
            roles = await conn.fetchval("SELECT COUNT(*) FROM job_roles")
            levels = await conn.fetchval("SELECT COUNT(*) FROM levels")
            templates = await conn.fetchval("SELECT COUNT(*) FROM role_templates")
            users = await conn.fetchval("SELECT COUNT(*) FROM users")
            sessions = await conn.fetchval("SELECT COUNT(*) FROM interview_sessions")

            return {
                "questions": questions,
                "roles": roles,
                "levels": levels,
                "templates": templates,
                "users": users,
                "sessions": sessions,
            }
    except Exception as e:
        return {"error": str(e)}
