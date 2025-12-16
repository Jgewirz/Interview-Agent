"""
Response Service
Business logic for submitting and scoring interview responses
"""

import json
from decimal import Decimal
from typing import Optional
from uuid import UUID, uuid4

from ..lib.db import get_connection
from ..lib.errors import NotFoundError, ValidationError
from .openai_service import OpenAIService


# Standard scoring dimensions
SCORING_DIMENSIONS = ["communication", "relevance", "depth", "examples", "structure"]


class ResponseService:
    """Service for response operations"""

    @staticmethod
    async def validate_session_exists(session_id: UUID) -> bool:
        """Check if an interview session exists"""
        async with get_connection() as conn:
            row = await conn.fetchrow(
                "SELECT id FROM interview_sessions WHERE id = $1",
                session_id,
            )
            return row is not None

    @staticmethod
    async def get_session_question_count(session_id: UUID) -> int:
        """Get total question count for a session"""
        async with get_connection() as conn:
            row = await conn.fetchrow(
                "SELECT question_count FROM interview_sessions WHERE id = $1",
                session_id,
            )
            return row["question_count"] if row else 0

    @staticmethod
    async def submit_response(
        session_id: UUID,
        question_order: int,
        transcribed_text: str,
        audio_url: Optional[str] = None,
        response_duration_seconds: Optional[int] = None,
        follow_ups_asked: Optional[list[str]] = None,
    ) -> UUID:
        """
        Submit a candidate's response to a question.
        Returns the response ID.
        """
        # Validate session exists
        if not await ResponseService.validate_session_exists(session_id):
            raise NotFoundError("Session", str(session_id))

        # Validate question order is within session's question count
        question_count = await ResponseService.get_session_question_count(session_id)
        if question_order > question_count:
            raise ValidationError(
                f"Question order {question_order} exceeds session question count {question_count}"
            )

        response_id = uuid4()
        follow_ups_json = json.dumps(follow_ups_asked or [])

        async with get_connection() as conn:
            # Check if response already exists for this question order
            existing = await conn.fetchrow(
                """
                SELECT id FROM responses
                WHERE session_id = $1 AND question_order = $2
                """,
                session_id,
                question_order,
            )

            if existing:
                # Update existing response
                await conn.execute(
                    """
                    UPDATE responses SET
                        transcribed_text = $3,
                        audio_url = $4,
                        response_duration_seconds = $5,
                        follow_ups_asked = $6::jsonb,
                        answered_at = NOW()
                    WHERE session_id = $1 AND question_order = $2
                    """,
                    session_id,
                    question_order,
                    transcribed_text,
                    audio_url,
                    response_duration_seconds,
                    follow_ups_json,
                )
                return existing["id"]
            else:
                # Insert new response
                await conn.execute(
                    """
                    INSERT INTO responses (
                        id, session_id, question_order,
                        transcribed_text, audio_url, response_duration_seconds,
                        follow_ups_asked, answered_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, NOW())
                    """,
                    response_id,
                    session_id,
                    question_order,
                    transcribed_text,
                    audio_url,
                    response_duration_seconds,
                    follow_ups_json,
                )
                return response_id

    @staticmethod
    async def score_response(
        response_id: UUID,
        dimension_scores: list[dict],
    ) -> dict:
        """
        Score a response with dimension-level scores.
        Returns overall score and dimension details.
        """
        async with get_connection() as conn:
            # Validate response exists
            response = await conn.fetchrow(
                "SELECT id, session_id FROM responses WHERE id = $1",
                response_id,
            )
            if not response:
                raise NotFoundError("Response", str(response_id))

            # Validate all dimensions are present
            provided_dims = {s["dimension"] for s in dimension_scores}
            missing_dims = set(SCORING_DIMENSIONS) - provided_dims
            if missing_dims:
                raise ValidationError(
                    f"Missing dimension scores: {', '.join(missing_dims)}"
                )

            # Calculate overall score (average of dimensions)
            total_score = sum(s["score"] for s in dimension_scores)
            overall_score = Decimal(total_score) / Decimal(len(dimension_scores))
            overall_score = overall_score.quantize(Decimal("0.01"))

            # Insert/update dimension scores
            for score in dimension_scores:
                await conn.execute(
                    """
                    INSERT INTO response_scores (
                        id, response_id, dimension, score, feedback, highlights, improvements
                    ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7::jsonb)
                    ON CONFLICT (response_id, dimension)
                    DO UPDATE SET
                        score = $4,
                        feedback = $5,
                        highlights = $6::jsonb,
                        improvements = $7::jsonb
                    """,
                    uuid4(),
                    response_id,
                    score["dimension"],
                    score["score"],
                    score.get("feedback", ""),
                    json.dumps(score.get("highlights", [])),
                    json.dumps(score.get("improvements", [])),
                )

            # Update overall score on response
            await conn.execute(
                """
                UPDATE responses SET overall_score = $2
                WHERE id = $1
                """,
                response_id,
                overall_score,
            )

            return {
                "response_id": response_id,
                "overall_score": overall_score,
                "dimension_scores": dimension_scores,
            }

    @staticmethod
    async def ai_score_response(
        response_id: UUID,
        question_text: str,
        question_type: Optional[str] = None,
        rubric_good_signals: Optional[list[str]] = None,
        rubric_red_flags: Optional[list[str]] = None,
        role_name: Optional[str] = None,
        level_name: Optional[str] = None,
    ) -> dict:
        """
        Score a response using GPT-4 AI.
        Calls OpenAI service and saves the scores.
        """
        async with get_connection() as conn:
            # Get the response text
            response = await conn.fetchrow(
                "SELECT id, session_id, transcribed_text FROM responses WHERE id = $1",
                response_id,
            )
            if not response:
                raise NotFoundError("Response", str(response_id))

            response_text = response["transcribed_text"]

        # Call OpenAI for scoring
        ai_result = await OpenAIService.score_response(
            question_text=question_text,
            response_text=response_text,
            question_type=question_type,
            rubric_good_signals=rubric_good_signals,
            rubric_red_flags=rubric_red_flags,
            role_name=role_name,
            level_name=level_name,
        )

        # Convert AI result to our format and save
        dimension_scores = ai_result["dimensions"]
        result = await ResponseService.score_response(
            response_id=response_id,
            dimension_scores=dimension_scores,
        )

        # Add AI-specific metadata
        result["overall_feedback"] = ai_result.get("overall_feedback", "")
        result["model_used"] = ai_result.get("model_used", "gpt-4o")

        return result

    @staticmethod
    async def get_response(response_id: UUID) -> Optional[dict]:
        """Get a single response with its scores"""
        async with get_connection() as conn:
            row = await conn.fetchrow(
                """
                SELECT
                    r.id, r.session_id, r.question_id, r.question_order,
                    r.transcribed_text, r.audio_url, r.response_duration_seconds,
                    r.follow_ups_asked, r.overall_score,
                    r.asked_at, r.answered_at, r.created_at
                FROM responses r
                WHERE r.id = $1
                """,
                response_id,
            )

            if not row:
                return None

            # Get dimension scores
            scores = await conn.fetch(
                """
                SELECT dimension, score, feedback, highlights, improvements
                FROM response_scores
                WHERE response_id = $1
                """,
                response_id,
            )

            return {
                "id": row["id"],
                "session_id": row["session_id"],
                "question_id": row["question_id"],
                "question_order": row["question_order"],
                "transcribed_text": row["transcribed_text"],
                "audio_url": row["audio_url"],
                "response_duration_seconds": row["response_duration_seconds"],
                "follow_ups_asked": row["follow_ups_asked"] or [],
                "overall_score": row["overall_score"],
                "asked_at": row["asked_at"],
                "answered_at": row["answered_at"],
                "created_at": row["created_at"],
                "dimension_scores": [
                    {
                        "dimension": s["dimension"],
                        "score": s["score"],
                        "feedback": s["feedback"],
                        "highlights": s["highlights"] or [],
                        "improvements": s["improvements"] or [],
                    }
                    for s in scores
                ],
            }

    @staticmethod
    async def get_session_responses(session_id: UUID) -> list[dict]:
        """Get all responses for a session"""
        # Validate session exists
        if not await ResponseService.validate_session_exists(session_id):
            raise NotFoundError("Session", str(session_id))

        async with get_connection() as conn:
            rows = await conn.fetch(
                """
                SELECT
                    r.id, r.session_id, r.question_id, r.question_order,
                    r.transcribed_text, r.audio_url, r.response_duration_seconds,
                    r.follow_ups_asked, r.overall_score,
                    r.asked_at, r.answered_at, r.created_at
                FROM responses r
                WHERE r.session_id = $1
                ORDER BY r.question_order
                """,
                session_id,
            )

            responses = []
            for row in rows:
                # Get dimension scores for each response
                scores = await conn.fetch(
                    """
                    SELECT dimension, score, feedback, highlights, improvements
                    FROM response_scores
                    WHERE response_id = $1
                    """,
                    row["id"],
                )

                responses.append(
                    {
                        "id": row["id"],
                        "session_id": row["session_id"],
                        "question_id": row["question_id"],
                        "question_order": row["question_order"],
                        "transcribed_text": row["transcribed_text"],
                        "audio_url": row["audio_url"],
                        "response_duration_seconds": row["response_duration_seconds"],
                        "follow_ups_asked": row["follow_ups_asked"] or [],
                        "overall_score": row["overall_score"],
                        "asked_at": row["asked_at"],
                        "answered_at": row["answered_at"],
                        "created_at": row["created_at"],
                        "dimension_scores": [
                            {
                                "dimension": s["dimension"],
                                "score": s["score"],
                                "feedback": s["feedback"],
                                "highlights": s["highlights"] or [],
                                "improvements": s["improvements"] or [],
                            }
                            for s in scores
                        ],
                    }
                )

            return responses
