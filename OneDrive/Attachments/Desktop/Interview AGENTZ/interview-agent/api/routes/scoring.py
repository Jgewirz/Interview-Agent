"""
Enhanced Scoring API Endpoints
Rubric-driven, evidence-based scoring with practice recommendations
"""

from uuid import UUID
from fastapi import APIRouter, HTTPException, Depends, Query

from ..models.scoring import (
    ScoreAnswerRequest,
    GetSessionScoreRequest,
    AnswerScoreOutput,
    SessionAggregationOutput,
    ScoringDimension,
    QuestionType,
)
from ..services.scoring_engine import get_scoring_engine, ScoringEngine
from ..services.session_aggregator import get_session_aggregator, SessionAggregator
from ..lib.errors import NotFoundError, ValidationError


router = APIRouter(prefix="/api/scoring", tags=["scoring"])


# ============================================================================
# ANSWER SCORING ENDPOINTS
# ============================================================================

@router.post("/answer", response_model=AnswerScoreOutput)
async def score_answer(
    request: ScoreAnswerRequest,
    engine: ScoringEngine = Depends(get_scoring_engine),
):
    """
    Score a single answer using hybrid deterministic + LLM scoring.

    The scoring system:
    1. Loads rubric context (BARS anchors, good signals, red flags) from database
    2. Runs fast deterministic checks (STAR structure, metrics, etc.)
    3. Runs LLM evaluation against rubric anchors
    4. Combines scores with confidence weighting
    5. Extracts evidence quotes from the answer
    6. Identifies missed signals and red flags
    7. Generates follow-up recommendations

    Returns scores on a 1-5 scale for each applicable dimension:
    - 1 = Missing fundamentals
    - 2 = Below expectations
    - 3 = Meets level expectations
    - 4 = Above expectations
    - 5 = Exceptional
    """
    try:
        result = await engine.score_answer(
            session_id=request.session_id,
            question_id=request.question_id,
            answer_text=request.answer_text,
            response_id=request.response_id,
            role_slug=request.role_slug,
            level_slug=request.level_slug,
            industry_slug=request.industry_slug,
            company_type=request.company_type,
            question_type=request.question_type,
            rubric_good_signals=request.rubric_good_signals,
            rubric_red_flags=request.rubric_red_flags,
            use_llm=request.use_llm,
            include_followups=request.include_followups,
        )
        return result

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {str(e)}")


@router.post("/answer/{response_id}/save")
async def save_answer_score(
    response_id: UUID,
    request: ScoreAnswerRequest,
    engine: ScoringEngine = Depends(get_scoring_engine),
):
    """
    Score an answer and persist results to database.

    This endpoint both scores the answer and saves the results to the
    response_scores table, updating the response's overall_score.
    """
    try:
        # Score the answer
        result = await engine.score_answer(
            session_id=request.session_id,
            question_id=request.question_id,
            answer_text=request.answer_text,
            response_id=response_id,
            role_slug=request.role_slug,
            level_slug=request.level_slug,
            industry_slug=request.industry_slug,
            company_type=request.company_type,
            question_type=request.question_type,
            rubric_good_signals=request.rubric_good_signals,
            rubric_red_flags=request.rubric_red_flags,
            use_llm=request.use_llm,
            include_followups=request.include_followups,
        )

        # Save to database
        await engine.save_scores_to_db(response_id, result)

        return {"status": "saved", "score_output": result}

    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scoring failed: {str(e)}")


# ============================================================================
# SESSION SCORING ENDPOINTS
# ============================================================================

@router.get("/session/{session_id}", response_model=SessionAggregationOutput)
async def get_session_score(
    session_id: UUID,
    include_practice_plan: bool = Query(True, description="Include personalized practice plan"),
    aggregator: SessionAggregator = Depends(get_session_aggregator),
):
    """
    Get aggregated scoring for an entire interview session.

    Returns:
    - Competency-level scores (e.g., leadership: 3.5, communication: 4.2)
    - Dimension averages across all responses
    - Top strengths with supporting evidence
    - Top gaps with missed signals
    - Overall score and performance band
    - Practice plan with recommended questions
    """
    try:
        result = await aggregator.get_session_score(
            session_id=session_id,
            include_practice_plan=include_practice_plan,
        )
        return result

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Aggregation failed: {str(e)}")


@router.post("/session/{session_id}/save")
async def save_session_score(
    session_id: UUID,
    include_practice_plan: bool = Query(True),
    aggregator: SessionAggregator = Depends(get_session_aggregator),
):
    """
    Calculate and save session aggregation to database.

    This persists:
    - Session-level scores to session_aggregations table
    - Practice recommendations to practice_recommendations table
    """
    try:
        # Calculate aggregation
        result = await aggregator.get_session_score(
            session_id=session_id,
            include_practice_plan=include_practice_plan,
        )

        # Save to database
        await aggregator.save_aggregation_to_db(result)

        return {"status": "saved", "session_aggregation": result}

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Aggregation failed: {str(e)}")


@router.get("/session/{session_id}/practice-plan")
async def get_practice_plan(
    session_id: UUID,
    aggregator: SessionAggregator = Depends(get_session_aggregator),
):
    """
    Get just the practice plan for a session.

    Returns:
    - Focus areas ranked by priority
    - Recommended question IDs
    - Difficulty band for next session
    """
    try:
        result = await aggregator.get_session_score(
            session_id=session_id,
            include_practice_plan=True,
        )

        return {
            "session_id": session_id,
            "practice_plan": result.practice_plan,
            "next_session_focus": result.next_session_focus,
            "recommended_question_ids": result.recommended_question_ids,
            "difficulty_band": result.difficulty_band,
        }

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# RUBRIC ENDPOINTS
# ============================================================================

@router.get("/dimensions")
async def get_scoring_dimensions():
    """
    Get all available scoring dimensions with metadata.

    Returns the dimension slugs, names, descriptions, and
    which question types they apply to.
    """
    return {
        "dimensions": [
            {
                "slug": dim.value,
                "name": dim.value.replace('_', ' ').title(),
                "applicable_to": get_applicable_question_types(dim),
            }
            for dim in ScoringDimension
        ]
    }


@router.get("/dimensions/{dimension_slug}/anchors")
async def get_dimension_anchors(
    dimension_slug: str,
    level_slug: str = Query(None, description="Filter by level"),
    role_slug: str = Query(None, description="Filter by role"),
    engine: ScoringEngine = Depends(get_scoring_engine),
):
    """
    Get BARS anchors for a specific dimension.

    BARS (Behaviorally Anchored Rating Scale) anchors provide
    specific descriptions of what each score level (1-5) looks like.
    """
    try:
        dimension = ScoringDimension(dimension_slug)
    except ValueError:
        raise HTTPException(status_code=404, detail=f"Unknown dimension: {dimension_slug}")

    pool = await engine._get_pool()

    anchor_row = await pool.fetchrow("""
        SELECT * FROM get_bars_anchors($1, $2, $3)
    """, dimension_slug, level_slug, role_slug)

    if not anchor_row:
        raise HTTPException(status_code=404, detail="No anchors found")

    return {
        "dimension": dimension_slug,
        "level": level_slug,
        "role": role_slug,
        "anchors": {
            "score_1": anchor_row['score_1_anchor'],
            "score_2": "Between score 1 and 3",
            "score_3": anchor_row['score_3_anchor'],
            "score_4": "Between score 3 and 5",
            "score_5": anchor_row['score_5_anchor'],
        },
        "signals": {
            "score_1_signals": anchor_row.get('score_1_signals') or [],
            "score_3_signals": anchor_row.get('score_3_signals') or [],
            "score_5_signals": anchor_row.get('score_5_signals') or [],
        }
    }


# ============================================================================
# HELPERS
# ============================================================================

def get_applicable_question_types(dimension: ScoringDimension) -> list[str]:
    """Get question types that use this dimension"""
    mapping = {
        ScoringDimension.RELEVANCE: ['all'],
        ScoringDimension.STRUCTURE: ['behavioral', 'situational'],
        ScoringDimension.DEPTH_FOR_LEVEL: ['all'],
        ScoringDimension.CORRECTNESS: ['technical'],
        ScoringDimension.REASONING_TRADEOFFS: ['technical', 'situational'],
        ScoringDimension.COMMUNICATION: ['all'],
        ScoringDimension.OWNERSHIP: ['behavioral', 'situational'],
        ScoringDimension.IMPACT: ['behavioral', 'situational'],
        ScoringDimension.PROFESSIONALISM: ['all'],
    }
    return mapping.get(dimension, ['all'])
