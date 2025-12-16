"""
Scoring Engine
Orchestrates deterministic and LLM scoring to produce complete, evidence-based scores
"""

import asyncio
from typing import Optional
from uuid import UUID
from decimal import Decimal

import asyncpg

from ..models.scoring import (
    ScoringDimension,
    QuestionType,
    CompanyType,
    RubricContext,
    BARSAnchor,
    AnswerScoreOutput,
    DimensionScoreOutput,
    FollowupRecommendation,
    RecommendationType,
    ScorerType,
    calculate_overall_score,
    get_overall_band,
)
from .deterministic_scorer import get_deterministic_scorer, DeterministicScorer
from .rubric_llm_scorer import get_rubric_llm_scorer, RubricLLMScorer
from ..lib.db import get_db_pool
from ..lib.errors import NotFoundError, ValidationError


# ============================================================================
# SCORING ENGINE
# ============================================================================

class ScoringEngine:
    """
    Main scoring engine that:
    1. Loads rubric context from database
    2. Runs deterministic scoring for fast/reliable signals
    3. Runs LLM scoring with rubric anchors
    4. Combines and validates results
    5. Generates follow-up recommendations
    """

    def __init__(self):
        self.deterministic: DeterministicScorer = get_deterministic_scorer()
        self.llm_scorer: RubricLLMScorer = get_rubric_llm_scorer()
        self._pool: Optional[asyncpg.Pool] = None

    async def _get_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            self._pool = await get_db_pool()
        return self._pool

    # ========================================================================
    # MAIN SCORING FUNCTION
    # ========================================================================

    async def score_answer(
        self,
        session_id: UUID,
        question_id: UUID,
        answer_text: str,
        response_id: Optional[UUID] = None,
        role_slug: Optional[str] = None,
        level_slug: Optional[str] = None,
        industry_slug: Optional[str] = None,
        company_type: Optional[CompanyType] = None,
        question_type: Optional[QuestionType] = None,
        rubric_good_signals: Optional[list[str]] = None,
        rubric_red_flags: Optional[list[str]] = None,
        use_llm: bool = True,
        include_followups: bool = True,
    ) -> AnswerScoreOutput:
        """
        Score a single answer using hybrid deterministic + LLM scoring.

        Args:
            session_id: Interview session ID
            question_id: Question being answered
            answer_text: The candidate's answer
            response_id: Optional existing response record ID
            role_slug: Job role (loaded from session if not provided)
            level_slug: Experience level (loaded from session if not provided)
            industry_slug: Industry context
            company_type: Company type for calibration
            question_type: Type of question (loaded from question if not provided)
            rubric_good_signals: Override good signals
            rubric_red_flags: Override red flags
            use_llm: Whether to use LLM scoring (True) or deterministic only (False)
            include_followups: Whether to generate follow-up recommendations

        Returns:
            Complete AnswerScoreOutput with scores, evidence, and recommendations
        """

        # 1. Load rubric context
        rubric_context = await self._load_rubric_context(
            session_id=session_id,
            question_id=question_id,
            role_slug=role_slug,
            level_slug=level_slug,
            industry_slug=industry_slug,
            company_type=company_type,
            question_type=question_type,
            good_signals_override=rubric_good_signals,
            red_flags_override=rubric_red_flags,
        )

        # 2. Determine which dimensions to score based on question type
        dimensions_to_score = self._get_applicable_dimensions(rubric_context.question_type)

        # 3. Run deterministic scoring
        det_features = self.deterministic.extract_features(
            answer_text=answer_text,
            question_text=rubric_context.question_text,
            question_type=rubric_context.question_type,
        )
        det_red_flags = self.deterministic.get_red_flags(det_features)

        # 4. Run LLM scoring if enabled
        llm_dimension_scores = []
        llm_red_flags = []
        llm_summary = ""

        if use_llm:
            try:
                llm_dimension_scores, llm_red_flags, llm_summary = await self.llm_scorer.score_with_rubric(
                    answer_text=answer_text,
                    rubric_context=rubric_context,
                    dimensions_to_score=dimensions_to_score,
                )
            except Exception as e:
                # Log error but continue with deterministic only
                print(f"[ScoringEngine] LLM scoring failed: {e}")
                use_llm = False

        # 5. Combine deterministic and LLM scores
        combined_scores, combined_confidence = self._combine_scores(
            deterministic_features=det_features,
            llm_scores=llm_dimension_scores,
            dimensions=dimensions_to_score,
            question_type=rubric_context.question_type,
        )

        # 6. Combine red flags
        all_red_flags = []
        for rf in det_red_flags:
            all_red_flags.append({
                'flag': rf['flag'],
                'quote': rf.get('evidence'),
                'severity': rf['severity']
            })
        for rf in llm_red_flags:
            all_red_flags.append({
                'flag': rf.flag,
                'quote': rf.quote,
                'severity': rf.severity
            })

        # 7. Build evidence and missed signals dictionaries
        evidence_quotes = {}
        missed_signals = {}
        for dim_score in llm_dimension_scores:
            evidence_quotes[dim_score.dimension] = [q.text for q in dim_score.evidence_quotes]
            missed_signals[dim_score.dimension] = [s.signal for s in dim_score.missed_signals]

        # 8. Calculate overall score
        overall_score = calculate_overall_score(
            combined_scores,
            rubric_context.dimension_weights
        )

        # 9. Generate summary
        if llm_summary:
            overall_summary = llm_summary
        else:
            band = get_overall_band(overall_score)
            overall_summary = f"Overall score: {overall_score:.1f}/5 ({band.value}). "
            if det_features.has_star_structure:
                overall_summary += "Good STAR structure. "
            if det_features.has_quantified_impact:
                overall_summary += "Includes quantified metrics. "
            if det_features.blames_others:
                overall_summary += "Warning: blame language detected. "

        # 10. Generate follow-up recommendations
        followup_recommendations = []
        if include_followups:
            followup_recommendations = await self._generate_recommendations(
                dimension_scores=llm_dimension_scores if llm_dimension_scores else [],
                combined_scores=combined_scores,
                rubric_context=rubric_context,
                det_features=det_features,
            )

        # 11. Build output
        return AnswerScoreOutput(
            question_id=question_id,
            response_id=response_id,
            role_slug=rubric_context.role_slug,
            level_slug=rubric_context.level_slug,
            industry_slug=rubric_context.industry_slug,
            company_type=rubric_context.company_type,
            question_type=rubric_context.question_type,
            scores=combined_scores,
            dimension_confidence=combined_confidence,
            evidence_quotes=evidence_quotes,
            missed_signals=missed_signals,
            red_flags_triggered=[
                {'flag': rf['flag'], 'quote': rf.get('quote'), 'severity': rf['severity']}
                for rf in all_red_flags
            ],
            overall_score=overall_score,
            overall_summary=overall_summary,
            followup_recommendations=followup_recommendations,
            scorer_type=ScorerType.HYBRID if use_llm else ScorerType.DETERMINISTIC,
            rubric_version_id=None,  # TODO: Track rubric versions
        )

    # ========================================================================
    # HELPER METHODS
    # ========================================================================

    async def _load_rubric_context(
        self,
        session_id: UUID,
        question_id: UUID,
        role_slug: Optional[str] = None,
        level_slug: Optional[str] = None,
        industry_slug: Optional[str] = None,
        company_type: Optional[CompanyType] = None,
        question_type: Optional[QuestionType] = None,
        good_signals_override: Optional[list[str]] = None,
        red_flags_override: Optional[list[str]] = None,
    ) -> RubricContext:
        """Load full rubric context from database"""

        pool = await self._get_pool()

        # Load session context if not provided
        if not role_slug or not level_slug:
            session_data = await pool.fetchrow("""
                SELECT
                    jr.slug as role_slug,
                    jr.name as role_name,
                    l.slug as level_slug,
                    l.name as level_name
                FROM interview_sessions s
                JOIN job_roles jr ON s.job_role_id = jr.id
                LEFT JOIN levels l ON l.id = (
                    SELECT level_id FROM role_templates
                    WHERE job_role_id = jr.id
                    LIMIT 1
                )
                WHERE s.id = $1
            """, session_id)

            if not session_data:
                raise NotFoundError("Session", str(session_id))

            role_slug = role_slug or session_data['role_slug']
            level_slug = level_slug or session_data.get('level_slug', 'mid')
            role_name = session_data['role_name']
            level_name = session_data.get('level_name', 'Mid-Level')
        else:
            # Lookup names
            role_row = await pool.fetchrow("SELECT name FROM job_roles WHERE slug = $1", role_slug)
            role_name = role_row['name'] if role_row else role_slug

            level_row = await pool.fetchrow("SELECT name FROM levels WHERE slug = $1", level_slug)
            level_name = level_row['name'] if level_row else level_slug

        # Load question data
        question_data = await pool.fetchrow("""
            SELECT
                q.question_text,
                qc.name as category_name,
                q.question_type,
                q.rubric_good_signals,
                q.red_flags,
                q.ideal_answer_elements,
                q.competency,
                q.industry
            FROM questions q
            JOIN question_categories qc ON q.category_id = qc.id
            WHERE q.id = $1
        """, question_id)

        if not question_data:
            raise NotFoundError("Question", str(question_id))

        # Determine question type
        q_type = question_type
        if not q_type:
            q_type_str = question_data.get('question_type') or question_data.get('category_name', 'general')
            try:
                q_type = QuestionType(q_type_str.lower())
            except ValueError:
                q_type = QuestionType.GENERAL

        # Load BARS anchors for applicable dimensions
        dimensions = self._get_applicable_dimensions(q_type)
        bars_anchors = {}

        for dim in dimensions:
            anchor_row = await pool.fetchrow("""
                SELECT * FROM get_bars_anchors($1, $2, $3)
            """, dim.value, level_slug, role_slug)

            if anchor_row:
                bars_anchors[dim] = BARSAnchor(
                    dimension_slug=dim.value,
                    level_slug=level_slug,
                    role_slug=role_slug,
                    score_1_anchor=anchor_row['score_1_anchor'],
                    score_2_anchor="Between score 1 and 3",
                    score_3_anchor=anchor_row['score_3_anchor'],
                    score_4_anchor="Between score 3 and 5",
                    score_5_anchor=anchor_row['score_5_anchor'],
                    score_1_signals=anchor_row.get('score_1_signals') or [],
                    score_3_signals=anchor_row.get('score_3_signals') or [],
                    score_5_signals=anchor_row.get('score_5_signals') or [],
                )

        # Load dimension weights
        weights_rows = await pool.fetch("""
            SELECT * FROM get_dimension_weights($1)
        """, q_type.value)
        dimension_weights = {
            ScoringDimension(r['dimension_slug']): float(r['weight'])
            for r in weights_rows
            if r['dimension_slug'] in [d.value for d in ScoringDimension]
        }

        # Build context
        return RubricContext(
            question_id=question_id,
            question_text=question_data['question_text'],
            question_type=q_type,
            role_slug=role_slug,
            role_name=role_name,
            level_slug=level_slug,
            level_name=level_name,
            industry_slug=industry_slug or question_data.get('industry'),
            company_type=company_type,
            good_signals=good_signals_override or (question_data.get('rubric_good_signals') or []),
            red_flags=red_flags_override or (question_data.get('red_flags') or []),
            ideal_answer_elements=question_data.get('ideal_answer_elements') or [],
            competency=question_data.get('competency'),
            bars_anchors=bars_anchors,
            dimension_weights=dimension_weights,
        )

    def _get_applicable_dimensions(self, question_type: QuestionType) -> list[ScoringDimension]:
        """Get dimensions applicable to a question type"""

        # Base dimensions for all types
        base = [
            ScoringDimension.RELEVANCE,
            ScoringDimension.COMMUNICATION,
            ScoringDimension.DEPTH_FOR_LEVEL,
        ]

        if question_type == QuestionType.BEHAVIORAL:
            return base + [
                ScoringDimension.STRUCTURE,
                ScoringDimension.OWNERSHIP,
                ScoringDimension.IMPACT,
            ]
        elif question_type == QuestionType.TECHNICAL:
            return base + [
                ScoringDimension.CORRECTNESS,
                ScoringDimension.REASONING_TRADEOFFS,
            ]
        elif question_type == QuestionType.SITUATIONAL:
            return base + [
                ScoringDimension.STRUCTURE,
                ScoringDimension.REASONING_TRADEOFFS,
                ScoringDimension.IMPACT,
            ]
        else:  # GENERAL
            return base + [
                ScoringDimension.PROFESSIONALISM,
            ]

    def _combine_scores(
        self,
        deterministic_features,
        llm_scores: list[DimensionScoreOutput],
        dimensions: list[ScoringDimension],
        question_type: QuestionType,
    ) -> tuple[dict[ScoringDimension, int], dict[ScoringDimension, float]]:
        """Combine deterministic and LLM scores"""

        combined_scores = {}
        combined_confidence = {}

        # Index LLM scores
        llm_score_map = {s.dimension: s for s in llm_scores}

        for dim in dimensions:
            # Get deterministic score
            det_score, det_conf, _ = self.deterministic.score_dimension_deterministic(
                dim, deterministic_features, question_type
            )

            # Get LLM score
            llm_score_obj = llm_score_map.get(dim)
            llm_score = llm_score_obj.score if llm_score_obj else None
            llm_conf = llm_score_obj.confidence if llm_score_obj else 0.0

            # Combine based on confidence
            if det_score is not None and llm_score is not None:
                # Weighted average based on confidence
                total_conf = det_conf + llm_conf
                if total_conf > 0:
                    combined_scores[dim] = round(
                        (det_score * det_conf + llm_score * llm_conf) / total_conf
                    )
                    combined_confidence[dim] = min(0.95, (det_conf + llm_conf) / 2)
                else:
                    combined_scores[dim] = llm_score
                    combined_confidence[dim] = 0.5
            elif llm_score is not None:
                combined_scores[dim] = llm_score
                combined_confidence[dim] = llm_conf
            elif det_score is not None:
                combined_scores[dim] = det_score
                combined_confidence[dim] = det_conf
            else:
                # Default to meets bar
                combined_scores[dim] = 3
                combined_confidence[dim] = 0.3

        return combined_scores, combined_confidence

    async def _generate_recommendations(
        self,
        dimension_scores: list[DimensionScoreOutput],
        combined_scores: dict[ScoringDimension, int],
        rubric_context: RubricContext,
        det_features,
    ) -> list[FollowupRecommendation]:
        """Generate follow-up recommendations based on scoring results"""

        recommendations = []

        # Find weak dimensions
        for dim, score in combined_scores.items():
            if score <= 2:
                recommendations.append(FollowupRecommendation(
                    type=RecommendationType.PRACTICE_DIMENSION,
                    target_slug=dim.value,
                    reason=f"Score of {score}/5 indicates need for improvement"
                ))

        # Check for missing STAR components in behavioral
        if rubric_context.question_type == QuestionType.BEHAVIORAL:
            missing_star = {'situation', 'task', 'action', 'result'} - set(det_features.star_components_found)
            if missing_star:
                recommendations.append(FollowupRecommendation(
                    type=RecommendationType.ASK_FOLLOWUP,
                    target_slug='structure',
                    reason=f"Missing STAR components: {', '.join(missing_star)}"
                ))

        # Check for missing quantification in impact dimension
        if ScoringDimension.IMPACT in combined_scores and combined_scores[ScoringDimension.IMPACT] <= 3:
            if not det_features.has_quantified_impact:
                recommendations.append(FollowupRecommendation(
                    type=RecommendationType.ASK_FOLLOWUP,
                    target_slug='impact',
                    reason="No quantified metrics - ask for specific numbers"
                ))

        # Competency drilling
        if rubric_context.competency:
            avg_score = sum(combined_scores.values()) / len(combined_scores) if combined_scores else 3
            if avg_score < 3:
                recommendations.append(FollowupRecommendation(
                    type=RecommendationType.DRILL_COMPETENCY,
                    target_slug=rubric_context.competency,
                    reason=f"Low average score ({avg_score:.1f}) for {rubric_context.competency}"
                ))

        # Cap recommendations
        return recommendations[:5]

    # ========================================================================
    # DATABASE PERSISTENCE
    # ========================================================================

    async def save_scores_to_db(
        self,
        response_id: UUID,
        score_output: AnswerScoreOutput
    ) -> None:
        """Persist scores to database"""

        pool = await self._get_pool()

        async with pool.acquire() as conn:
            async with conn.transaction():
                # Update overall score on response
                await conn.execute("""
                    UPDATE responses
                    SET overall_score = $1
                    WHERE id = $2
                """, Decimal(str(score_output.overall_score)), response_id)

                # Insert/update dimension scores
                for dim, score in score_output.scores.items():
                    evidence = score_output.evidence_quotes.get(dim, [])
                    missed = score_output.missed_signals.get(dim, [])
                    confidence = score_output.dimension_confidence.get(dim, 0.5)

                    await conn.execute("""
                        INSERT INTO response_scores (
                            response_id, dimension, dimension_slug, score,
                            confidence, evidence_quotes, missed_signals,
                            scorer_type, feedback
                        )
                        VALUES ($1, $2, $2, $3, $4, $5, $6, $7, $8)
                        ON CONFLICT (response_id, dimension) DO UPDATE SET
                            score = EXCLUDED.score,
                            confidence = EXCLUDED.confidence,
                            evidence_quotes = EXCLUDED.evidence_quotes,
                            missed_signals = EXCLUDED.missed_signals,
                            scorer_type = EXCLUDED.scorer_type,
                            feedback = EXCLUDED.feedback
                    """,
                        response_id,
                        dim.value,
                        score,
                        confidence,
                        evidence,
                        missed,
                        score_output.scorer_type.value,
                        ""  # Could add dimension-specific feedback
                    )


# Singleton instance
_scoring_engine: Optional[ScoringEngine] = None


def get_scoring_engine() -> ScoringEngine:
    """Get singleton scoring engine instance"""
    global _scoring_engine
    if _scoring_engine is None:
        _scoring_engine = ScoringEngine()
    return _scoring_engine
