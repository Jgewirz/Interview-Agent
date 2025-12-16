"""
Interview Models (Pydantic schemas)
Request/Response models for interview endpoints
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ======================
# Role & Level Models
# ======================


class RoleResponse(BaseModel):
    """Job role response"""

    id: UUID
    slug: str
    name: str
    description: Optional[str] = None
    industry: Optional[str] = None
    experience_level: Optional[str] = None


class LevelResponse(BaseModel):
    """Career level response"""

    id: UUID
    slug: str
    name: str
    description: Optional[str] = None
    years_experience_min: int
    years_experience_max: Optional[int] = None
    difficulty_min: int
    difficulty_max: int


# ======================
# Interview Generation Models
# ======================


class GenerateInterviewRequest(BaseModel):
    """Request to generate an interview session"""

    role_slug: str = Field(..., description="Job role slug (e.g., 'software_eng', 'pm')")
    level_slug: str = Field(..., description="Career level slug (e.g., 'junior', 'senior')")
    company_style: Optional[str] = Field(
        None, description="Company style: 'faang', 'startup', 'enterprise', 'consulting'"
    )
    focus_tags: Optional[list[str]] = Field(
        None, description="Focus areas (e.g., ['system_design', 'leadership'])"
    )
    interview_length_minutes: int = Field(
        30, ge=10, le=120, description="Target interview length"
    )
    question_count: int = Field(10, ge=5, le=25, description="Number of questions")


class SessionQuestion(BaseModel):
    """A question in the interview session"""

    order: int
    section: str  # warmup, core, depth, wrapup
    question_id: str
    category: str
    question_text: str
    context: Optional[str] = None
    competency: list[str]
    expected_depth_by_level: str
    rubric_good_signals: list[str]
    rubric_red_flags: list[str]
    followups: list[str]
    timebox_minutes: int


class CoverageMap(BaseModel):
    """Question coverage by category"""

    behavioral: int = 0
    technical: int = 0
    situational: int = 0
    general: int = 0


class SessionMeta(BaseModel):
    """Interview session metadata"""

    role_slug: str
    level_slug: str
    role_name: str
    level_name: str
    interview_length_minutes: int
    question_count: int
    template_used: str
    coverage: CoverageMap
    focus_tags: Optional[list[str]] = None
    company_style: Optional[str] = None


class InterviewSession(BaseModel):
    """Complete interview session"""

    meta: SessionMeta
    session: list[SessionQuestion]
    notes_for_interviewer: list[str]


class GenerateInterviewResponse(BaseModel):
    """Response for generate interview endpoint"""

    success: bool
    session_id: UUID
    interview: InterviewSession


class InsufficientCoverageResponse(BaseModel):
    """Response when database doesn't have enough questions"""

    success: bool = False
    status: str = "insufficient_db_coverage"
    missing_areas: list[str]
    suggested_relaxations: list[str]


# ======================
# Stored Session Models
# ======================


class StoredSession(BaseModel):
    """Session stored in database"""

    id: UUID
    user_id: Optional[UUID] = None
    role_slug: str
    level_slug: str
    company_style: Optional[str] = None
    question_count: int
    session_data: dict  # Full InterviewSession as JSON
    status: str  # 'created', 'in_progress', 'completed'
    created_at: datetime
    updated_at: datetime


class GetSessionResponse(BaseModel):
    """Response for get session endpoint"""

    success: bool
    session: StoredSession
