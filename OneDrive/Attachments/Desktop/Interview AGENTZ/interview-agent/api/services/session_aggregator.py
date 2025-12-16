"""
Session Aggregation Service
Aggregates scores across a session and generates practice plans
"""

from typing import Optional
from uuid import UUID
from decimal import Decimal
from collections import defaultdict

import asyncpg

from ..models.scoring import (
    ScoringDimension,
    OverallBand,
    SessionAggregationOutput,
    CompetencyScore,
    DimensionAggregate,
    StrengthGap,
    PracticePlanItem,
    get_overall_band,
)
from ..lib.db import get_db_pool


# ============================================================================
# SESSION AGGREGATOR
# ============================================================================

class SessionAggregator:
    """
    Aggregates scoring results across an entire interview session.
    Identifies strengths, gaps, and generates personalized practice plans.
    """

    def __init__(self):
        self._pool: Optional[asyncpg.Pool] = None

    async def _get_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            self._pool = await get_db_pool()
        return self._pool

    async def get_session_score(
        self,
        session_id: UUID,
        include_practice_plan: bool = True
    ) -> SessionAggregationOutput:
        """
        Calculate aggregated session score with competency totals,
        dimension averages, strengths, gaps, and practice plan.
        """

        pool = await self._get_pool()

        # 1. Load all response scores for the session
        scores_data = await pool.fetch("""
            SELECT
                r.id as response_id,
                r.question_id,
                r.question_order,
                r.overall_score as response_overall,
                rs.dimension,
                rs.dimension_slug,
                rs.score,
                rs.confidence,
                rs.evidence_quotes,
                rs.missed_signals,
                q.competency,
                q.question_type,
                qc.name as category_name
            FROM responses r
            JOIN response_scores rs ON rs.response_id = r.id
            JOIN questions q ON q.id = r.question_id
            JOIN question_categories qc ON qc.id = q.category_id
            WHERE r.session_id = $1
            ORDER BY r.question_order, rs.dimension
        """, session_id)

        if not scores_data:
            raise ValueError(f"No scores found for session {session_id}")

        # 2. Aggregate by dimension
        dimension_scores = defaultdict(list)
        for row in scores_data:
            dim_slug = row.get('dimension_slug') or row.get('dimension')
            if dim_slug:
                try:
                    dim = ScoringDimension(dim_slug)
                    dimension_scores[dim].append({
                        'score': row['score'],
                        'confidence': float(row['confidence'] or 0.5),
                        'evidence': row.get('evidence_quotes') or [],
                        'missed': row.get('missed_signals') or [],
                    })
                except ValueError:
                    pass  # Skip unknown dimensions

        dimension_aggregates = {}
        for dim, scores_list in dimension_scores.items():
            if scores_list:
                all_scores = [s['score'] for s in scores_list]
                dimension_aggregates[dim] = DimensionAggregate(
                    dimension=dim,
                    avg_score=round(sum(all_scores) / len(all_scores), 2),
                    min_score=min(all_scores),
                    max_score=max(all_scores),
                    response_count=len(all_scores),
                )

        # 3. Aggregate by competency
        competency_scores_raw = defaultdict(list)
        for row in scores_data:
            competency = row.get('competency')
            if competency and row['score']:
                competency_scores_raw[competency].append({
                    'score': row['score'],
                    'evidence': row.get('evidence_quotes') or [],
                    'question_order': row['question_order'],
                })

        competency_totals = []
        for comp, scores_list in competency_scores_raw.items():
            all_scores = [s['score'] for s in scores_list]
            all_evidence = []
            for s in scores_list:
                all_evidence.extend(s['evidence'][:2])  # Top 2 evidence per question

            competency_totals.append(CompetencyScore(
                competency_slug=comp,
                competency_name=comp.replace('_', ' ').title(),
                avg_score=round(sum(all_scores) / len(all_scores), 2),
                question_count=len(scores_list),
                evidence=all_evidence[:5],  # Cap at 5 evidence items
            ))

        # Sort by avg score
        competency_totals.sort(key=lambda x: x.avg_score, reverse=True)

        # 4. Identify strengths and gaps
        top_strengths = []
        top_gaps = []

        # From dimensions
        sorted_dims = sorted(
            dimension_aggregates.items(),
            key=lambda x: x[1].avg_score,
            reverse=True
        )

        for dim, agg in sorted_dims[:3]:
            if agg.avg_score >= 3.5:
                evidence = []
                for s in dimension_scores[dim]:
                    evidence.extend(s['evidence'][:1])
                top_strengths.append(StrengthGap(
                    category='dimension',
                    slug=dim.value,
                    avg_score=agg.avg_score,
                    evidence=evidence[:3],
                ))

        for dim, agg in sorted_dims[-3:]:
            if agg.avg_score <= 3.0:
                missed = []
                for s in dimension_scores[dim]:
                    missed.extend(s['missed'][:1])
                top_gaps.append(StrengthGap(
                    category='dimension',
                    slug=dim.value,
                    avg_score=agg.avg_score,
                    evidence=missed[:3],
                ))

        # From competencies
        for comp in competency_totals[:2]:
            if comp.avg_score >= 3.5:
                top_strengths.append(StrengthGap(
                    category='competency',
                    slug=comp.competency_slug,
                    avg_score=comp.avg_score,
                    evidence=comp.evidence[:2],
                ))

        for comp in competency_totals[-2:]:
            if comp.avg_score <= 3.0:
                top_gaps.append(StrengthGap(
                    category='competency',
                    slug=comp.competency_slug,
                    avg_score=comp.avg_score,
                    evidence=[],  # Gaps don't have positive evidence
                ))

        # 5. Calculate overall
        if dimension_aggregates:
            overall_score = sum(
                agg.avg_score for agg in dimension_aggregates.values()
            ) / len(dimension_aggregates)
        else:
            overall_score = 3.0

        overall_band = get_overall_band(overall_score)

        # 6. Generate summary
        summary = self._generate_summary(
            overall_score=overall_score,
            overall_band=overall_band,
            top_strengths=top_strengths,
            top_gaps=top_gaps,
            competency_totals=competency_totals,
        )

        # 7. Generate practice plan
        practice_plan = []
        next_session_focus = []
        recommended_question_ids = []
        difficulty_band = (1, 5)

        if include_practice_plan:
            practice_plan, next_session_focus, recommended_question_ids, difficulty_band = \
                await self._generate_practice_plan(
                    session_id=session_id,
                    top_gaps=top_gaps,
                    dimension_aggregates=dimension_aggregates,
                    competency_totals=competency_totals,
                    overall_score=overall_score,
                )

        return SessionAggregationOutput(
            session_id=session_id,
            competency_totals=competency_totals,
            dimension_aggregates=dimension_aggregates,
            top_strengths=top_strengths[:5],
            top_gaps=top_gaps[:5],
            overall_score=round(overall_score, 2),
            overall_band=overall_band,
            summary=summary,
            practice_plan=practice_plan,
            next_session_focus=next_session_focus,
            recommended_question_ids=recommended_question_ids,
            difficulty_band=difficulty_band,
        )

    def _generate_summary(
        self,
        overall_score: float,
        overall_band: OverallBand,
        top_strengths: list[StrengthGap],
        top_gaps: list[StrengthGap],
        competency_totals: list[CompetencyScore],
    ) -> str:
        """Generate a human-readable summary"""

        band_descriptions = {
            OverallBand.NEEDS_WORK: "needs significant improvement",
            OverallBand.DEVELOPING: "is developing but not yet at the expected level",
            OverallBand.MEETS_BAR: "meets the expected bar for this level",
            OverallBand.STRONG: "demonstrates strong performance",
            OverallBand.EXCEPTIONAL: "shows exceptional performance",
        }

        summary = f"Overall performance {band_descriptions[overall_band]} (score: {overall_score:.1f}/5). "

        if top_strengths:
            strength_names = [s.slug.replace('_', ' ') for s in top_strengths[:2]]
            summary += f"Key strengths: {', '.join(strength_names)}. "

        if top_gaps:
            gap_names = [g.slug.replace('_', ' ') for g in top_gaps[:2]]
            summary += f"Areas for improvement: {', '.join(gap_names)}. "

        if competency_totals:
            best_comp = competency_totals[0]
            if best_comp.avg_score >= 4.0:
                summary += f"Particularly strong in {best_comp.competency_name}. "

        return summary

    async def _generate_practice_plan(
        self,
        session_id: UUID,
        top_gaps: list[StrengthGap],
        dimension_aggregates: dict[ScoringDimension, DimensionAggregate],
        competency_totals: list[CompetencyScore],
        overall_score: float,
    ) -> tuple[list[PracticePlanItem], list[str], list[UUID], tuple[int, int]]:
        """Generate personalized practice plan"""

        pool = await self._get_pool()

        practice_plan = []
        next_session_focus = []

        # Get session context for question recommendations
        session_data = await pool.fetchrow("""
            SELECT job_role_id FROM interview_sessions WHERE id = $1
        """, session_id)
        job_role_id = session_data['job_role_id'] if session_data else None

        # Priority 1: Address top gaps
        priority = 1
        for gap in top_gaps[:3]:
            reason = f"Low score ({gap.avg_score:.1f}/5) in {gap.slug.replace('_', ' ')}"
            practice_plan.append(PracticePlanItem(
                focus_area=gap.slug,
                priority=priority,
                reason=reason,
                recommended_question_ids=[],  # Will be filled below
                difficulty_range=(2, 4),  # Mid-range for practice
            ))
            next_session_focus.append(gap.slug)
            priority += 1

        # Priority 2: Dimensions with high variance (inconsistent)
        for dim, agg in dimension_aggregates.items():
            if agg.max_score - agg.min_score >= 2 and dim.value not in next_session_focus:
                practice_plan.append(PracticePlanItem(
                    focus_area=dim.value,
                    priority=priority,
                    reason=f"Inconsistent performance (range: {agg.min_score}-{agg.max_score})",
                    recommended_question_ids=[],
                    difficulty_range=(2, 4),
                ))
                next_session_focus.append(dim.value)
                priority += 1

        # Determine difficulty band based on overall score
        if overall_score < 2.5:
            difficulty_band = (1, 3)  # Easier questions
        elif overall_score < 3.5:
            difficulty_band = (2, 4)  # Mid-range
        else:
            difficulty_band = (3, 5)  # Harder questions for strong performers

        # Get recommended questions
        recommended_question_ids = []
        if job_role_id and next_session_focus:
            # Find questions that target the focus areas
            focus_conditions = " OR ".join([
                f"q.competency ILIKE '%{focus}%'" for focus in next_session_focus[:3]
            ])

            question_rows = await pool.fetch(f"""
                SELECT q.id
                FROM questions q
                WHERE q.job_role_id = $1
                  AND q.difficulty BETWEEN $2 AND $3
                  AND q.is_active = TRUE
                  AND ({focus_conditions})
                ORDER BY RANDOM()
                LIMIT 10
            """, job_role_id, difficulty_band[0], difficulty_band[1])

            recommended_question_ids = [row['id'] for row in question_rows]

            # If not enough, add general questions at the right difficulty
            if len(recommended_question_ids) < 5:
                more_questions = await pool.fetch("""
                    SELECT q.id
                    FROM questions q
                    WHERE (q.job_role_id = $1 OR q.job_role_id IS NULL)
                      AND q.difficulty BETWEEN $2 AND $3
                      AND q.is_active = TRUE
                      AND q.id NOT IN (SELECT unnest($4::uuid[]))
                    ORDER BY RANDOM()
                    LIMIT $5
                """, job_role_id, difficulty_band[0], difficulty_band[1],
                    recommended_question_ids, 10 - len(recommended_question_ids))

                recommended_question_ids.extend([row['id'] for row in more_questions])

        return practice_plan[:5], next_session_focus[:5], recommended_question_ids[:10], difficulty_band

    async def save_aggregation_to_db(
        self,
        aggregation: SessionAggregationOutput
    ) -> None:
        """Persist session aggregation to database"""

        pool = await self._get_pool()

        # Serialize data
        competency_scores_json = [
            {
                'slug': c.competency_slug,
                'name': c.competency_name,
                'avg_score': c.avg_score,
                'question_count': c.question_count,
                'evidence': c.evidence,
            }
            for c in aggregation.competency_totals
        ]

        dimension_averages_json = {
            dim.value: agg.avg_score
            for dim, agg in aggregation.dimension_aggregates.items()
        }

        top_strengths_json = [
            {'category': s.category, 'slug': s.slug, 'avg_score': s.avg_score, 'evidence': s.evidence}
            for s in aggregation.top_strengths
        ]

        top_gaps_json = [
            {'category': g.category, 'slug': g.slug, 'avg_score': g.avg_score, 'evidence': g.evidence}
            for g in aggregation.top_gaps
        ]

        await pool.execute("""
            INSERT INTO session_aggregations (
                session_id, competency_scores, dimension_averages,
                top_strengths, top_gaps, overall_score, overall_band, summary_text
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (session_id) DO UPDATE SET
                competency_scores = EXCLUDED.competency_scores,
                dimension_averages = EXCLUDED.dimension_averages,
                top_strengths = EXCLUDED.top_strengths,
                top_gaps = EXCLUDED.top_gaps,
                overall_score = EXCLUDED.overall_score,
                overall_band = EXCLUDED.overall_band,
                summary_text = EXCLUDED.summary_text,
                scored_at = NOW()
        """,
            aggregation.session_id,
            competency_scores_json,
            dimension_averages_json,
            top_strengths_json,
            top_gaps_json,
            Decimal(str(aggregation.overall_score)),
            aggregation.overall_band.value,
            aggregation.summary,
        )

        # Save practice recommendations
        for item in aggregation.practice_plan:
            await pool.execute("""
                INSERT INTO practice_recommendations (
                    session_id, recommendation_type, target_slug, target_type,
                    reason, recommended_question_ids, difficulty_band_min, difficulty_band_max, priority
                )
                VALUES ($1, 'practice_dimension', $2, 'dimension', $3, $4, $5, $6, $7)
            """,
                aggregation.session_id,
                item.focus_area,
                item.reason,
                item.recommended_question_ids,
                item.difficulty_range[0],
                item.difficulty_range[1],
                item.priority,
            )


# Singleton instance
_session_aggregator: Optional[SessionAggregator] = None


def get_session_aggregator() -> SessionAggregator:
    """Get singleton session aggregator instance"""
    global _session_aggregator
    if _session_aggregator is None:
        _session_aggregator = SessionAggregator()
    return _session_aggregator
