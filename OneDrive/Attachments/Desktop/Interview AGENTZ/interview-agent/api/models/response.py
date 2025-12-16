"""
Response Models (Pydantic schemas)
Request/Response models for interview response and scoring endpoints
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ======================
# Submit Response Models
# ======================


class SubmitResponseRequest(BaseModel):
    """Request to submit a candidate's response to a question"""

    question_order: int = Field(..., ge=1, description="Order of question in session (1-indexed)")
    transcribed_text: str = Field(..., min_length=1, description="Transcribed text of the response")
    audio_url: Optional[str] = Field(None, description="URL to audio recording (S3/storage)")
    response_duration_seconds: Optional[int] = Field(None, ge=1, description="Duration of response in seconds")
    follow_ups_asked: Optional[list[str]] = Field(default=[], description="Follow-up questions asked")


class SubmitResponseResponse(BaseModel):
    """Response after submitting a candidate's response"""

    success: bool
    response_id: UUID
    session_id: UUID
    question_order: int
    message: str = "Response recorded successfully"


# ======================
# Score Response Models
# ======================


class DimensionScore(BaseModel):
    """Score for a single dimension"""

    dimension: str = Field(..., description="Dimension: communication, relevance, depth, examples, structure")
    score: int = Field(..., ge=1, le=10, description="Score from 1-10")
    feedback: str = Field(..., description="AI feedback for this dimension")
    highlights: list[str] = Field(default=[], description="What was done well")
    improvements: list[str] = Field(default=[], description="Areas for improvement")


class ScoreResponseRequest(BaseModel):
    """Request to score a response (manual or trigger AI scoring)"""

    response_id: UUID = Field(..., description="ID of the response to score")
    # If scores provided, use them; otherwise trigger AI scoring
    scores: Optional[list[DimensionScore]] = Field(None, description="Manual dimension scores (optional)")
    # For AI scoring - provide question context
    use_ai: bool = Field(False, description="Use GPT-4 AI to score the response")
    question_text: Optional[str] = Field(None, description="The interview question (required for AI scoring)")
    question_type: Optional[str] = Field(None, description="Type: behavioral, technical, situational, general")
    rubric_good_signals: Optional[list[str]] = Field(None, description="Expected positive indicators")
    rubric_red_flags: Optional[list[str]] = Field(None, description="Warning signs to look for")
    role_name: Optional[str] = Field(None, description="Job role being interviewed for")
    level_name: Optional[str] = Field(None, description="Career level (junior, senior, etc.)")


class ScoreResponseResponse(BaseModel):
    """Response after scoring"""

    success: bool
    response_id: UUID
    overall_score: Decimal
    dimension_scores: list[DimensionScore]
    overall_feedback: Optional[str] = None  # AI-generated overall feedback
    model_used: Optional[str] = None  # "gpt-4o" if AI scoring was used
    message: str = "Response scored successfully"


# ======================
# Get Response Models
# ======================


class ResponseDetail(BaseModel):
    """Full response detail with scores"""

    id: UUID
    session_id: UUID
    question_id: Optional[UUID]
    question_order: int
    transcribed_text: str
    audio_url: Optional[str]
    response_duration_seconds: Optional[int]
    follow_ups_asked: list[str]
    overall_score: Optional[Decimal]
    asked_at: datetime
    answered_at: Optional[datetime]
    created_at: datetime
    dimension_scores: list[DimensionScore] = []


class GetResponsesResponse(BaseModel):
    """Response for getting all responses in a session"""

    success: bool
    session_id: UUID
    responses: list[ResponseDetail]
    total_count: int
