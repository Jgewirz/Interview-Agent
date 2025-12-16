"""
Response Routes
Endpoints for submitting and scoring interview responses
"""

from uuid import UUID

from fastapi import APIRouter, HTTPException

from ..lib.errors import NotFoundError, ValidationError
from ..models.response import (
    DimensionScore,
    GetResponsesResponse,
    ResponseDetail,
    ScoreResponseRequest,
    ScoreResponseResponse,
    SubmitResponseRequest,
    SubmitResponseResponse,
)
from ..services.response_service import ResponseService

router = APIRouter()


# ======================
# Submit Response
# ======================


@router.post("/interview/{session_id}/respond", response_model=SubmitResponseResponse)
async def submit_response(session_id: UUID, request: SubmitResponseRequest):
    """
    Submit a candidate's response to a question.

    This endpoint records the transcribed text (and optionally audio URL)
    for a specific question in the interview session.

    The question_order is 1-indexed (1 = first question).
    """
    try:
        response_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=request.question_order,
            transcribed_text=request.transcribed_text,
            audio_url=request.audio_url,
            response_duration_seconds=request.response_duration_seconds,
            follow_ups_asked=request.follow_ups_asked,
        )

        return SubmitResponseResponse(
            success=True,
            response_id=response_id,
            session_id=session_id,
            question_order=request.question_order,
            message="Response recorded successfully",
        )

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ======================
# Score Response
# ======================


@router.post("/interview/{session_id}/score", response_model=ScoreResponseResponse)
async def score_response(session_id: UUID, request: ScoreResponseRequest):
    """
    Score a response with dimension-level scores.

    Dimensions: communication, relevance, depth, examples, structure

    Each dimension is scored 1-10 with:
    - feedback: AI explanation
    - highlights: What was done well
    - improvements: Areas for improvement

    The overall score is the average of all dimensions.

    **AI Scoring**: Set `use_ai=true` and provide `question_text` to use GPT-4
    for automatic scoring. Optionally include rubric_good_signals, rubric_red_flags,
    role_name, and level_name for more accurate evaluation.
    """
    try:
        # Validate session exists (for URL consistency)
        if not await ResponseService.validate_session_exists(session_id):
            raise NotFoundError("Session", str(session_id))

        # AI Scoring
        if request.use_ai:
            if not request.question_text:
                raise ValidationError(
                    "question_text is required for AI scoring"
                )

            result = await ResponseService.ai_score_response(
                response_id=request.response_id,
                question_text=request.question_text,
                question_type=request.question_type,
                rubric_good_signals=request.rubric_good_signals,
                rubric_red_flags=request.rubric_red_flags,
                role_name=request.role_name,
                level_name=request.level_name,
            )

            return ScoreResponseResponse(
                success=True,
                response_id=result["response_id"],
                overall_score=result["overall_score"],
                dimension_scores=[DimensionScore(**s) for s in result["dimension_scores"]],
                overall_feedback=result.get("overall_feedback"),
                model_used=result.get("model_used"),
                message="Response scored by AI successfully",
            )

        # Manual Scoring
        if not request.scores:
            raise ValidationError(
                "Either provide manual scores or set use_ai=true with question_text"
            )

        # Convert Pydantic models to dicts
        dimension_scores = [s.model_dump() for s in request.scores]

        result = await ResponseService.score_response(
            response_id=request.response_id,
            dimension_scores=dimension_scores,
        )

        return ScoreResponseResponse(
            success=True,
            response_id=result["response_id"],
            overall_score=result["overall_score"],
            dimension_scores=[DimensionScore(**s) for s in result["dimension_scores"]],
            message="Response scored successfully",
        )

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ======================
# Get Responses
# ======================


@router.get("/interview/{session_id}/responses", response_model=GetResponsesResponse)
async def get_session_responses(session_id: UUID):
    """
    Get all responses for an interview session.

    Returns responses ordered by question_order, including:
    - Transcribed text
    - Audio URL (if recorded)
    - Overall score (if scored)
    - Dimension scores with feedback
    """
    try:
        responses = await ResponseService.get_session_responses(session_id)

        return GetResponsesResponse(
            success=True,
            session_id=session_id,
            responses=[
                ResponseDetail(
                    id=r["id"],
                    session_id=r["session_id"],
                    question_id=r["question_id"],
                    question_order=r["question_order"],
                    transcribed_text=r["transcribed_text"],
                    audio_url=r["audio_url"],
                    response_duration_seconds=r["response_duration_seconds"],
                    follow_ups_asked=r["follow_ups_asked"],
                    overall_score=r["overall_score"],
                    asked_at=r["asked_at"],
                    answered_at=r["answered_at"],
                    created_at=r["created_at"],
                    dimension_scores=[
                        DimensionScore(**s) for s in r["dimension_scores"]
                    ],
                )
                for r in responses
            ],
            total_count=len(responses),
        )

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/response/{response_id}")
async def get_response(response_id: UUID):
    """
    Get a single response by ID with its scores.
    """
    response = await ResponseService.get_response(response_id)

    if not response:
        raise HTTPException(status_code=404, detail=f"Response not found: {response_id}")

    return {
        "success": True,
        "response": ResponseDetail(
            id=response["id"],
            session_id=response["session_id"],
            question_id=response["question_id"],
            question_order=response["question_order"],
            transcribed_text=response["transcribed_text"],
            audio_url=response["audio_url"],
            response_duration_seconds=response["response_duration_seconds"],
            follow_ups_asked=response["follow_ups_asked"],
            overall_score=response["overall_score"],
            asked_at=response["asked_at"],
            answered_at=response["answered_at"],
            created_at=response["created_at"],
            dimension_scores=[
                DimensionScore(**s) for s in response["dimension_scores"]
            ],
        ),
    }
