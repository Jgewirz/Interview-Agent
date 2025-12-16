"""
Interview Service
Business logic for generating and managing interview sessions
"""

import json
import subprocess
import sys
from typing import Optional
from uuid import UUID, uuid4

from ..lib.db import get_connection
from ..lib.errors import DatabaseError, InsufficientCoverageError, NotFoundError


class InterviewService:
    """Service for interview operations"""

    @staticmethod
    async def get_all_roles() -> list[dict]:
        """Get all active job roles"""
        async with get_connection() as conn:
            rows = await conn.fetch("""
                SELECT id, slug, name, description, industry, experience_level
                FROM job_roles
                WHERE is_active = true
                ORDER BY name
            """)
            return [dict(row) for row in rows]

    @staticmethod
    async def get_all_levels() -> list[dict]:
        """Get all career levels"""
        async with get_connection() as conn:
            rows = await conn.fetch("""
                SELECT id, slug, name, description,
                       years_experience_min, years_experience_max,
                       difficulty_min, difficulty_max
                FROM levels
                ORDER BY display_order
            """)
            return [dict(row) for row in rows]

    @staticmethod
    async def get_role_by_slug(slug: str) -> Optional[dict]:
        """Get a role by slug"""
        async with get_connection() as conn:
            row = await conn.fetchrow("""
                SELECT id, slug, name, description, industry, experience_level
                FROM job_roles
                WHERE slug = $1 AND is_active = true
            """, slug)
            return dict(row) if row else None

    @staticmethod
    async def get_level_by_slug(slug: str) -> Optional[dict]:
        """Get a level by slug"""
        async with get_connection() as conn:
            row = await conn.fetchrow("""
                SELECT id, slug, name, description,
                       years_experience_min, years_experience_max,
                       difficulty_min, difficulty_max
                FROM levels
                WHERE slug = $1
            """, slug)
            return dict(row) if row else None

    @staticmethod
    async def generate_interview(
        role_slug: str,
        level_slug: str,
        company_style: Optional[str] = None,
        focus_tags: Optional[list[str]] = None,
        interview_length_minutes: int = 30,
        question_count: int = 10,
    ) -> dict:
        """
        Generate an interview session by calling the TypeScript agent.
        Returns the generated session data.
        """
        # Validate role and level exist
        role = await InterviewService.get_role_by_slug(role_slug)
        if not role:
            raise NotFoundError("Role", role_slug)

        level = await InterviewService.get_level_by_slug(level_slug)
        if not level:
            raise NotFoundError("Level", level_slug)

        # Build input for TypeScript agent
        agent_input = {
            "role_slug": role_slug,
            "level_slug": level_slug,
            "interview_length_minutes": interview_length_minutes,
            "question_count": question_count,
        }
        if company_style:
            agent_input["company_style"] = company_style
        if focus_tags:
            agent_input["focus_tags"] = focus_tags

        # Call TypeScript agent
        try:
            result = subprocess.run(
                ["node", "dist/index.js", json.dumps(agent_input)],
                cwd="agent",
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
            )

            # Parse the output (JSON is on stdout, logs on stderr)
            if result.returncode != 0:
                # Check if it's an insufficient coverage error
                try:
                    error_data = json.loads(result.stdout)
                    if error_data.get("status") == "insufficient_db_coverage":
                        raise InsufficientCoverageError(
                            missing_areas=error_data.get("missing_areas", []),
                            suggestions=error_data.get("suggested_relaxations", []),
                        )
                except json.JSONDecodeError:
                    pass
                raise DatabaseError(f"Agent failed: {result.stderr}")

            session_data = json.loads(result.stdout)
            return session_data

        except subprocess.TimeoutExpired:
            raise DatabaseError("Interview generation timed out")
        except json.JSONDecodeError as e:
            raise DatabaseError(f"Invalid agent response: {e}")

    @staticmethod
    async def save_session(
        session_data: dict,
        user_id: Optional[UUID] = None,
    ) -> UUID:
        """Save an interview session to the database"""
        session_id = uuid4()
        meta = session_data.get("meta", {})

        async with get_connection() as conn:
            await conn.execute("""
                INSERT INTO interview_sessions (
                    id, user_id, job_role_id,
                    question_count, status
                )
                SELECT
                    $1, $2, jr.id,
                    $3, 'in_progress'
                FROM job_roles jr
                WHERE jr.slug = $4
            """,
                session_id,
                user_id,
                meta.get("question_count", 0),
                meta.get("role_slug"),
            )

        return session_id

    @staticmethod
    async def get_session(session_id: UUID) -> Optional[dict]:
        """Get an interview session by ID"""
        async with get_connection() as conn:
            row = await conn.fetchrow("""
                SELECT
                    s.id,
                    s.user_id,
                    jr.slug as role_slug,
                    s.question_count,
                    s.status,
                    s.started_at,
                    s.completed_at,
                    s.created_at
                FROM interview_sessions s
                LEFT JOIN job_roles jr ON s.job_role_id = jr.id
                WHERE s.id = $1
            """, session_id)

            if not row:
                return None

            return {
                "id": row["id"],
                "user_id": row["user_id"],
                "role_slug": row["role_slug"],
                "question_count": row["question_count"],
                "status": row["status"],
                "started_at": row["started_at"],
                "completed_at": row["completed_at"],
                "created_at": row["created_at"],
            }

    @staticmethod
    async def update_session_status(session_id: UUID, status: str) -> bool:
        """Update session status"""
        async with get_connection() as conn:
            # Update status and set completed_at if completing
            if status == "completed":
                result = await conn.execute("""
                    UPDATE interview_sessions
                    SET status = $2, completed_at = NOW()
                    WHERE id = $1
                """, session_id, status)
            else:
                result = await conn.execute("""
                    UPDATE interview_sessions
                    SET status = $2
                    WHERE id = $1
                """, session_id, status)
            return result == "UPDATE 1"
