"""
Calibration Loader - Load and Format Calibration Examples for Few-Shot Prompts

This module retrieves calibration examples from the database and formats them
for injection into LLM evaluation prompts as few-shot examples.

The loader ensures diverse score representation (low, mid, high) to calibrate
LLM scoring consistency.
"""

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Optional
from functools import lru_cache


@dataclass
class CalibrationExampleForPrompt:
    """A calibration example formatted for prompt injection."""
    question_text: str
    response_text: str
    expert_score: float
    calibration_type: str
    why_this_score: str
    dimension_scores: dict  # {dimension_slug: {score, evidence, reasoning}}


class CalibrationLoader:
    """
    Loads calibration examples from the database for few-shot prompt injection.

    Selects diverse examples (low, mid, high scores) to give the LLM
    reference points for consistent scoring.
    """

    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string or os.environ.get("DATABASE_URL")
        self._pool = None
        self._cache = {}  # In-memory cache for performance

    async def _get_pool(self):
        """Get or create connection pool."""
        if self._pool is None:
            try:
                import asyncpg
                self._pool = await asyncpg.create_pool(
                    self.connection_string,
                    min_size=1,
                    max_size=5
                )
            except ImportError:
                raise ImportError("asyncpg package required: pip install asyncpg")
        return self._pool

    async def get_calibration_examples(
        self,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
        num_examples: int = 3,
    ) -> list[CalibrationExampleForPrompt]:
        """
        Get diverse calibration examples for the given context.

        Selects examples with score diversity:
        - 1 low score (1-2.5)
        - 1 mid score (2.5-3.5)
        - 1 high score (3.5-5)

        Args:
            sector_slug: Industry sector
            role_slug: Job role
            level_slug: Experience level
            question_category: Question type
            num_examples: Target number of examples (default 3)

        Returns:
            List of CalibrationExampleForPrompt objects
        """
        cache_key = f"{sector_slug}:{role_slug}:{level_slug}:{question_category}"

        # Check cache first
        if cache_key in self._cache:
            return self._cache[cache_key]

        pool = await self._get_pool()

        async with pool.acquire() as conn:
            # Use the database function if available, otherwise manual query
            try:
                rows = await conn.fetch("""
                    SELECT * FROM get_calibration_examples($1, $2, $3, $4, $5)
                """, sector_slug, role_slug, level_slug, question_category, num_examples)
            except Exception:
                # Fallback to manual query if function doesn't exist
                rows = await self._manual_diverse_query(
                    conn, sector_slug, role_slug, level_slug, question_category
                )

            examples = []
            for row in rows:
                dimension_scores = {}
                if row.get("expert_dimension_scores"):
                    scores_data = row["expert_dimension_scores"]
                    if isinstance(scores_data, str):
                        scores_data = json.loads(scores_data)
                    for dim in scores_data:
                        dimension_scores[dim["dimension_slug"]] = {
                            "score": dim["score"],
                            "evidence": dim.get("evidence", ""),
                            "reasoning": dim.get("reasoning", ""),
                        }

                examples.append(CalibrationExampleForPrompt(
                    question_text=row["question_text"],
                    response_text=row["response_text"],
                    expert_score=float(row["expert_overall_score"]),
                    calibration_type=row["calibration_type"],
                    why_this_score=row.get("why_this_score", ""),
                    dimension_scores=dimension_scores,
                ))

            # Cache the results
            self._cache[cache_key] = examples
            return examples

    async def _manual_diverse_query(
        self,
        conn,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
    ) -> list:
        """Manually select diverse calibration examples when DB function unavailable."""

        # Get one low score example (1-2.5)
        low = await conn.fetchrow("""
            SELECT question_text, response_text, expert_overall_score,
                   expert_dimension_scores, calibration_type, why_this_score
            FROM calibration_examples
            WHERE sector_slug = $1 AND role_slug = $2 AND level_slug = $3
              AND question_category = $4
              AND is_verified = true AND is_active = true
              AND expert_overall_score <= 2.5
            ORDER BY RANDOM()
            LIMIT 1
        """, sector_slug, role_slug, level_slug, question_category)

        # Get one mid score example (2.5-3.5)
        mid = await conn.fetchrow("""
            SELECT question_text, response_text, expert_overall_score,
                   expert_dimension_scores, calibration_type, why_this_score
            FROM calibration_examples
            WHERE sector_slug = $1 AND role_slug = $2 AND level_slug = $3
              AND question_category = $4
              AND is_verified = true AND is_active = true
              AND expert_overall_score > 2.5 AND expert_overall_score <= 3.5
            ORDER BY RANDOM()
            LIMIT 1
        """, sector_slug, role_slug, level_slug, question_category)

        # Get one high score example (3.5-5)
        high = await conn.fetchrow("""
            SELECT question_text, response_text, expert_overall_score,
                   expert_dimension_scores, calibration_type, why_this_score
            FROM calibration_examples
            WHERE sector_slug = $1 AND role_slug = $2 AND level_slug = $3
              AND question_category = $4
              AND is_verified = true AND is_active = true
              AND expert_overall_score > 3.5
            ORDER BY RANDOM()
            LIMIT 1
        """, sector_slug, role_slug, level_slug, question_category)

        results = []
        for row in [low, mid, high]:
            if row:
                results.append(dict(row))

        return results

    async def get_calibration_examples_fallback(
        self,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
    ) -> list[CalibrationExampleForPrompt]:
        """
        Get calibration examples with fallback to broader context.

        Tries increasingly broader queries if specific context has no examples:
        1. Exact match (sector/role/level/category)
        2. Same role/level, any sector
        3. Same sector, any role/level
        4. Universal examples
        """
        # Try exact match first
        examples = await self.get_calibration_examples(
            sector_slug, role_slug, level_slug, question_category
        )
        if len(examples) >= 2:
            return examples

        pool = await self._get_pool()
        async with pool.acquire() as conn:
            # Try same role/level, any sector
            if len(examples) < 2:
                fallback = await conn.fetch("""
                    SELECT question_text, response_text, expert_overall_score,
                           expert_dimension_scores, calibration_type, why_this_score
                    FROM calibration_examples
                    WHERE role_slug = $1 AND level_slug = $2
                      AND question_category = $3
                      AND is_verified = true AND is_active = true
                    ORDER BY RANDOM()
                    LIMIT 3
                """, role_slug, level_slug, question_category)

                for row in fallback:
                    dimension_scores = {}
                    scores_data = row.get("expert_dimension_scores")
                    if scores_data:
                        if isinstance(scores_data, str):
                            scores_data = json.loads(scores_data)
                        for dim in scores_data:
                            dimension_scores[dim["dimension_slug"]] = {
                                "score": dim["score"],
                                "evidence": dim.get("evidence", ""),
                                "reasoning": dim.get("reasoning", ""),
                            }

                    examples.append(CalibrationExampleForPrompt(
                        question_text=row["question_text"],
                        response_text=row["response_text"],
                        expert_score=float(row["expert_overall_score"]),
                        calibration_type=row["calibration_type"],
                        why_this_score=row.get("why_this_score", ""),
                        dimension_scores=dimension_scores,
                    ))

            # Try universal examples (no context restrictions)
            if len(examples) < 2:
                universal = await conn.fetch("""
                    SELECT question_text, response_text, expert_overall_score,
                           expert_dimension_scores, calibration_type, why_this_score
                    FROM calibration_examples
                    WHERE question_category = $1
                      AND is_verified = true AND is_active = true
                    ORDER BY RANDOM()
                    LIMIT 3
                """, question_category)

                for row in universal:
                    dimension_scores = {}
                    scores_data = row.get("expert_dimension_scores")
                    if scores_data:
                        if isinstance(scores_data, str):
                            scores_data = json.loads(scores_data)
                        for dim in scores_data:
                            dimension_scores[dim["dimension_slug"]] = {
                                "score": dim["score"],
                                "evidence": dim.get("evidence", ""),
                                "reasoning": dim.get("reasoning", ""),
                            }

                    examples.append(CalibrationExampleForPrompt(
                        question_text=row["question_text"],
                        response_text=row["response_text"],
                        expert_score=float(row["expert_overall_score"]),
                        calibration_type=row["calibration_type"],
                        why_this_score=row.get("why_this_score", ""),
                        dimension_scores=dimension_scores,
                    ))

        return examples[:3]  # Return max 3 examples

    def format_examples_for_prompt(
        self,
        examples: list[CalibrationExampleForPrompt],
    ) -> str:
        """
        Format calibration examples for injection into evaluation prompt.

        Returns a formatted string ready to be inserted into the prompt.
        """
        if not examples:
            return ""

        formatted_parts = [
            "## Calibration Examples (Reference these for consistent scoring)\n",
            "Use these expert-scored examples as reference points:\n"
        ]

        for i, example in enumerate(examples, 1):
            score_label = self._get_score_label(example.expert_score)

            formatted_parts.append(f"\n### Example {i}: Score {example.expert_score} ({score_label})")
            formatted_parts.append(f"**Question:** {example.question_text}")
            formatted_parts.append(f"\n**Response:**")
            # Truncate long responses for prompt efficiency
            response_preview = example.response_text[:500]
            if len(example.response_text) > 500:
                response_preview += "..."
            formatted_parts.append(f"```\n{response_preview}\n```")

            formatted_parts.append(f"\n**Expert Score:** {example.expert_score}/5")
            formatted_parts.append(f"**Why this score:** {example.why_this_score}")

            # Add dimension scores summary
            if example.dimension_scores:
                dim_summary = ", ".join([
                    f"{slug}: {info['score']}"
                    for slug, info in example.dimension_scores.items()
                ])
                formatted_parts.append(f"**Dimensions:** {dim_summary}")

            formatted_parts.append("")  # Blank line between examples

        formatted_parts.append(
            "\n**Important:** Score the candidate's response relative to these examples. "
            "Similar quality should receive similar scores.\n"
        )

        return "\n".join(formatted_parts)

    def _get_score_label(self, score: float) -> str:
        """Get human-readable label for a score."""
        if score < 2.0:
            return "Poor"
        elif score < 3.0:
            return "Below Expectations"
        elif score < 4.0:
            return "Meets Bar"
        elif score < 4.5:
            return "Strong"
        else:
            return "Exceptional"

    def clear_cache(self):
        """Clear the in-memory cache."""
        self._cache = {}

    async def close(self):
        """Close the connection pool."""
        if self._pool:
            await self._pool.close()
            self._pool = None


# Static calibration examples for when database is unavailable
STATIC_CALIBRATION_EXAMPLES = {
    "behavioral": [
        CalibrationExampleForPrompt(
            question_text="Tell me about a time you had to handle a difficult situation with a coworker.",
            response_text="There was this one time at my last job where someone was annoying. I just tried to avoid them and eventually it was fine. I don't really remember the details but it worked out.",
            expert_score=2.0,
            calibration_type="anchor_2",
            why_this_score="Vague response lacking STAR structure, no specific details or actions taken, no clear outcome",
            dimension_scores={
                "relevance": {"score": 3, "evidence": "Addresses conflict but lacks detail", "reasoning": "On topic but minimal"},
                "structure": {"score": 2, "evidence": "No clear beginning/middle/end", "reasoning": "Rambling, no STAR"},
                "depth": {"score": 1, "evidence": "I don't really remember the details", "reasoning": "No depth whatsoever"},
                "examples": {"score": 2, "evidence": "Generic mention of avoiding", "reasoning": "No specific example"},
            }
        ),
        CalibrationExampleForPrompt(
            question_text="Tell me about a time you had to handle a difficult situation with a coworker.",
            response_text="Last year, a colleague and I disagreed about the project timeline. They wanted to rush the release while I was concerned about quality. I scheduled a one-on-one meeting where I listened to their deadline pressures from sales. Together, we identified which features were must-haves versus nice-to-haves. We agreed on a phased release that met the sales deadline with core features, then added the rest in a follow-up sprint. The client was happy with the initial release and the final product was higher quality than originally planned.",
            expert_score=4.0,
            calibration_type="anchor_4",
            why_this_score="Clear STAR structure, specific situation, demonstrates collaboration and problem-solving, concrete positive outcome",
            dimension_scores={
                "relevance": {"score": 5, "evidence": "Directly addresses coworker difficulty", "reasoning": "Perfect fit to question"},
                "structure": {"score": 4, "evidence": "Situation, one-on-one meeting, phased release, outcome", "reasoning": "Good STAR flow"},
                "depth": {"score": 4, "evidence": "Details about features, sales pressure, phases", "reasoning": "Appropriate depth"},
                "examples": {"score": 4, "evidence": "Specific meeting, phased release outcome", "reasoning": "Strong concrete example"},
            }
        ),
    ],
    "situational": [
        CalibrationExampleForPrompt(
            question_text="How would you handle a situation where you discover a critical error right before a deadline?",
            response_text="I would immediately escalate to my manager and let them decide what to do. It's important to follow the chain of command.",
            expert_score=2.5,
            calibration_type="anchor_2",
            why_this_score="Shows some awareness but passive approach, no problem-solving demonstrated, lacks depth",
            dimension_scores={
                "relevance": {"score": 3, "evidence": "Addresses the scenario", "reasoning": "On topic but minimal"},
                "structure": {"score": 2, "evidence": "Two short sentences", "reasoning": "No structure"},
                "depth": {"score": 2, "evidence": "Only mentions escalation", "reasoning": "Surface level"},
                "examples": {"score": 1, "evidence": "No examples", "reasoning": "Purely hypothetical with no detail"},
            }
        ),
        CalibrationExampleForPrompt(
            question_text="How would you handle a situation where you discover a critical error right before a deadline?",
            response_text="First, I would quickly assess the severity and scope of the error - is it a show-stopper or something we can document and fix post-launch? I'd immediately notify the relevant stakeholders: my manager, the QA lead, and potentially the client if they need to be aware. I would present options: delay the release by X time to fix it, release with documentation of the known issue, or implement a temporary workaround. I'd make a recommendation based on risk assessment. In my previous role, we found a data sync bug 2 hours before launch. I triaged it, found we could add a manual verification step as a temporary fix, and we launched on time while scheduling the permanent fix for the next sprint.",
            expert_score=4.5,
            calibration_type="anchor_5",
            why_this_score="Structured approach with assessment, communication, options, and real example. Shows judgment and leadership.",
            dimension_scores={
                "relevance": {"score": 5, "evidence": "Comprehensive approach to deadline/error scenario", "reasoning": "Addresses all aspects"},
                "structure": {"score": 5, "evidence": "First assess, then notify, present options, recommend", "reasoning": "Excellent logical flow"},
                "depth": {"score": 5, "evidence": "Risk assessment, stakeholder communication, concrete example", "reasoning": "Exceptional depth"},
                "examples": {"score": 5, "evidence": "Data sync bug 2 hours before launch", "reasoning": "Compelling real example with outcome"},
            }
        ),
    ],
    "technical": [
        CalibrationExampleForPrompt(
            question_text="Explain how you would design a caching layer for a high-traffic web application.",
            response_text="I would use Redis because it's fast.",
            expert_score=1.5,
            calibration_type="anchor_1",
            why_this_score="Extremely shallow answer, no design considerations, no understanding demonstrated beyond tool name",
            dimension_scores={
                "relevance": {"score": 2, "evidence": "Mentions caching tool", "reasoning": "Barely addresses question"},
                "structure": {"score": 1, "evidence": "Single sentence", "reasoning": "No structure"},
                "depth": {"score": 1, "evidence": "Only mentions Redis is fast", "reasoning": "No technical depth"},
                "examples": {"score": 1, "evidence": "None", "reasoning": "No examples or details"},
            }
        ),
        CalibrationExampleForPrompt(
            question_text="Explain how you would design a caching layer for a high-traffic web application.",
            response_text="I would implement a multi-tier caching strategy. At the edge, a CDN like CloudFront handles static assets. At the application layer, I'd use Redis for session data and frequently accessed database queries with a TTL strategy based on data volatility. For the cache invalidation strategy, I'd use a combination of time-based expiration for less critical data and event-driven invalidation for user-specific data when updates occur. Key considerations include cache warming on deployment, monitoring cache hit rates, and fallback behavior when the cache is unavailable. In my last project, we reduced database load by 70% and P95 latency from 400ms to 50ms using this approach.",
            expert_score=4.5,
            calibration_type="anchor_5",
            why_this_score="Multi-tier design, invalidation strategies, monitoring considerations, quantified results from experience",
            dimension_scores={
                "relevance": {"score": 5, "evidence": "Comprehensive caching design", "reasoning": "Fully addresses question"},
                "structure": {"score": 5, "evidence": "Edge to app layer, invalidation, considerations", "reasoning": "Logical progression"},
                "depth": {"score": 5, "evidence": "CDN, Redis, TTL, event-driven invalidation, monitoring", "reasoning": "Exceptional depth"},
                "examples": {"score": 5, "evidence": "70% reduction, 400ms to 50ms improvement", "reasoning": "Quantified real results"},
            }
        ),
    ],
}


def get_static_calibration_examples(
    question_category: str,
) -> list[CalibrationExampleForPrompt]:
    """Get static calibration examples when database is unavailable."""
    return STATIC_CALIBRATION_EXAMPLES.get(question_category, [])


class CalibrationPromptEnhancer:
    """
    Enhances evaluation prompts with calibration examples.

    Use this to wrap the existing LLM evaluator's prompt building
    with few-shot calibration.
    """

    def __init__(self, loader: CalibrationLoader = None):
        self.loader = loader

    async def enhance_prompt(
        self,
        original_prompt: str,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
    ) -> str:
        """
        Enhance an evaluation prompt with calibration examples.

        Inserts calibration examples after the rubric section.
        """
        if self.loader is None:
            # Use static examples
            examples = get_static_calibration_examples(question_category)
        else:
            try:
                examples = await self.loader.get_calibration_examples_fallback(
                    sector_slug, role_slug, level_slug, question_category
                )
            except Exception:
                # Fallback to static
                examples = get_static_calibration_examples(question_category)

        if not examples:
            return original_prompt

        # Format examples
        calibration_section = self.loader.format_examples_for_prompt(examples) if self.loader else self._format_static_examples(examples)

        # Find insertion point (after rubric, before candidate response)
        insertion_marker = "## Candidate's Response"
        if insertion_marker in original_prompt:
            parts = original_prompt.split(insertion_marker)
            return parts[0] + calibration_section + "\n" + insertion_marker + parts[1]
        else:
            # Append if marker not found
            return original_prompt + "\n\n" + calibration_section

    def _format_static_examples(
        self,
        examples: list[CalibrationExampleForPrompt],
    ) -> str:
        """Format static examples for prompt."""
        if not examples:
            return ""

        formatted = ["## Calibration Examples\n"]
        for i, ex in enumerate(examples, 1):
            formatted.append(f"### Example {i}: Score {ex.expert_score}")
            formatted.append(f"Q: {ex.question_text}")
            formatted.append(f"A: {ex.response_text[:300]}...")
            formatted.append(f"Score: {ex.expert_score}/5 - {ex.why_this_score}\n")

        return "\n".join(formatted)


if __name__ == "__main__":
    async def main():
        print("=== Calibration Loader Test ===\n")

        # Test static examples
        print("Static calibration examples:")
        for category in ["behavioral", "situational", "technical"]:
            examples = get_static_calibration_examples(category)
            print(f"\n{category.upper()}:")
            for ex in examples:
                print(f"  Score {ex.expert_score}: {ex.question_text[:60]}...")

        # Test prompt formatting
        print("\n\n=== Formatted for Prompt ===")
        loader = CalibrationLoader()
        examples = get_static_calibration_examples("behavioral")
        formatted = loader.format_examples_for_prompt(examples)
        print(formatted)

    asyncio.run(main())
