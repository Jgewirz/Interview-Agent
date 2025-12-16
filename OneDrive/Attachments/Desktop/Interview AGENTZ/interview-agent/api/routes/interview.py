"""
Interview Routes
Endpoints for interview generation and management
"""

from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..lib.errors import InsufficientCoverageError, NotFoundError
from ..models.interview import (
    GenerateInterviewRequest,
    GenerateInterviewResponse,
    GetSessionResponse,
    InsufficientCoverageResponse,
    LevelResponse,
    RoleResponse,
)
from ..services.interview_service import InterviewService

router = APIRouter()


# ======================
# Roles & Levels
# ======================


@router.get("/roles", response_model=list[RoleResponse])
async def get_roles():
    """
    Get all available job roles.

    Returns a list of roles that can be used for interview generation.
    """
    roles = await InterviewService.get_all_roles()
    return roles


@router.get("/levels", response_model=list[LevelResponse])
async def get_levels():
    """
    Get all available career levels.

    Returns a list of levels (junior, mid, senior, etc.) with difficulty ranges.
    """
    levels = await InterviewService.get_all_levels()
    return levels


@router.get("/roles/{slug}", response_model=RoleResponse)
async def get_role(slug: str):
    """Get a specific role by slug."""
    role = await InterviewService.get_role_by_slug(slug)
    if not role:
        raise HTTPException(status_code=404, detail=f"Role not found: {slug}")
    return role


@router.get("/levels/{slug}", response_model=LevelResponse)
async def get_level(slug: str):
    """Get a specific level by slug."""
    level = await InterviewService.get_level_by_slug(slug)
    if not level:
        raise HTTPException(status_code=404, detail=f"Level not found: {slug}")
    return level


# ======================
# Interview Generation
# ======================


@router.post("/interview/generate")
async def generate_interview(request: GenerateInterviewRequest):
    """
    Generate a new interview session.

    This calls the TypeScript interview agent to assemble a realistic
    interview session based on the role, level, and optional parameters.

    The session includes:
    - Questions ordered in realistic interview flow (warmup -> core -> depth -> wrapup)
    - Follow-up questions for each main question
    - Rubric signals (good signs and red flags)
    - Notes for the interviewer

    Returns the generated session with a session_id for tracking.
    """
    try:
        # Generate the interview session
        session_data = await InterviewService.generate_interview(
            role_slug=request.role_slug,
            level_slug=request.level_slug,
            company_style=request.company_style,
            focus_tags=request.focus_tags,
            interview_length_minutes=request.interview_length_minutes,
            question_count=request.question_count,
        )

        # Save to database
        session_id = await InterviewService.save_session(session_data)

        return {
            "success": True,
            "session_id": session_id,
            "interview": session_data,
        }

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    except InsufficientCoverageError as e:
        return InsufficientCoverageResponse(
            success=False,
            status="insufficient_db_coverage",
            missing_areas=e.details.get("missing_areas", []),
            suggested_relaxations=e.details.get("suggestions", []),
        )


@router.get("/interview/{session_id}")
async def get_interview(session_id: UUID):
    """
    Get an existing interview session by ID.

    Returns the full session data including all questions,
    follow-ups, and interviewer notes.
    """
    session = await InterviewService.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")

    return {
        "success": True,
        "session": session,
    }


@router.patch("/interview/{session_id}/status")
async def update_interview_status(session_id: UUID, status: str):
    """
    Update the status of an interview session.

    Valid statuses: 'created', 'in_progress', 'completed', 'cancelled'
    """
    valid_statuses = ["created", "in_progress", "completed", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}",
        )

    updated = await InterviewService.update_session_status(session_id, status)

    if not updated:
        raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")

    return {"success": True, "session_id": session_id, "status": status}
