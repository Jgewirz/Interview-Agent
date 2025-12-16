"""
Rubric-Based LLM Scoring Service
Scores answers using BARS anchors and extracts evidence quotes
"""

import json
import os
from typing import Optional
from openai import AsyncOpenAI

from ..models.scoring import (
    ScoringDimension,
    QuestionType,
    RubricContext,
    BARSAnchor,
    DimensionScoreOutput,
    EvidenceQuote,
    MissedSignal,
    RedFlagTriggered,
    validate_evidence_in_answer,
)
from ..lib.settings import Settings

settings = Settings()


# ============================================================================
# SYSTEM PROMPT FOR RUBRIC-BASED SCORING
# ============================================================================

RUBRIC_SCORING_SYSTEM_PROMPT = """You are an expert interview evaluator. Your job is to score interview answers using ONLY the provided rubric anchors.

CRITICAL RULES:
1. You MUST score using the provided BARS anchors - do not invent your own criteria
2. Every score MUST be accompanied by exact quote(s) from the answer as evidence
3. Scores are on a 1-5 scale only (not 1-10)
4. Evidence quotes MUST appear verbatim in the answer text
5. If you cannot find evidence for a score, you MUST note it as a missed signal
6. Red flags should only be triggered if they match patterns in the provided red_flags list

SCORING SCALE:
- 1 = Missing fundamentals (matches score_1_anchor)
- 2 = Below expectations (between 1 and 3)
- 3 = Meets level expectations (matches score_3_anchor)
- 4 = Above expectations (between 3 and 5)
- 5 = Exceptional (matches score_5_anchor)

OUTPUT FORMAT:
You must respond with a valid JSON object. No other text."""


def build_scoring_user_prompt(
    answer_text: str,
    rubric_context: RubricContext,
    dimensions_to_score: list[ScoringDimension]
) -> str:
    """Build the user prompt with rubric context"""

    # Build dimension rubrics section
    dimension_rubrics = []
    for dim in dimensions_to_score:
        anchor = rubric_context.bars_anchors.get(dim)
        if anchor:
            dimension_rubrics.append(f"""
### {dim.value.upper()}
- Score 1: {anchor.score_1_anchor}
- Score 2: (Between 1 and 3)
- Score 3: {anchor.score_3_anchor}
- Score 4: (Between 3 and 5)
- Score 5: {anchor.score_5_anchor}

Signals to look for at score 3+: {json.dumps(anchor.score_3_signals)}
Signals to look for at score 5: {json.dumps(anchor.score_5_signals)}
""")

    prompt = f"""## INTERVIEW CONTEXT
- Role: {rubric_context.role_name}
- Level: {rubric_context.level_name}
- Question Type: {rubric_context.question_type.value}
- Industry: {rubric_context.industry_slug or 'General'}

## QUESTION
{rubric_context.question_text}

## RUBRIC - WHAT GOOD LOOKS LIKE
Good Signals: {json.dumps(rubric_context.good_signals)}
Red Flags: {json.dumps(rubric_context.red_flags)}
{f"Ideal Answer Elements: {json.dumps(rubric_context.ideal_answer_elements)}" if rubric_context.ideal_answer_elements else ""}

## DIMENSION RUBRICS (BARS Anchors)
{"".join(dimension_rubrics)}

## CANDIDATE'S ANSWER
{answer_text}

## YOUR TASK
Score each dimension listed above using ONLY the provided BARS anchors.
For each dimension:
1. Find exact quotes from the answer that support your score
2. Note any signals from the rubric that were NOT demonstrated
3. Flag any red flags that were triggered

Respond with this exact JSON structure:
{{
    "dimensions": [
        {{
            "dimension": "relevance",
            "score": 3,
            "confidence": 0.85,
            "evidence_quotes": ["exact quote from answer"],
            "missed_signals": ["signal that should have been demonstrated but wasn't"],
            "matched_anchor": "The anchor description that best matches",
            "feedback": "Brief explanation of score"
        }}
    ],
    "red_flags_triggered": [
        {{
            "flag": "Description of red flag",
            "quote": "exact quote that triggered it",
            "severity": "high"
        }}
    ],
    "overall_summary": "2-3 sentence summary of the answer quality"
}}"""

    return prompt


# ============================================================================
# LLM SCORER CLASS
# ============================================================================

class RubricLLMScorer:
    """
    LLM-based scorer that uses BARS anchors and extracts evidence.
    Validates that evidence quotes actually appear in the answer.
    """

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = os.getenv("OPENAI_SCORING_MODEL", "gpt-4o")
        self.temperature = 0.2  # Low for consistency
        self.max_tokens = 2000

    async def score_with_rubric(
        self,
        answer_text: str,
        rubric_context: RubricContext,
        dimensions_to_score: list[ScoringDimension]
    ) -> tuple[list[DimensionScoreOutput], list[RedFlagTriggered], str]:
        """
        Score an answer using rubric context.

        Returns:
            - List of dimension scores with evidence
            - List of red flags triggered
            - Overall summary
        """

        # Build prompt
        user_prompt = build_scoring_user_prompt(
            answer_text,
            rubric_context,
            dimensions_to_score
        )

        # Call LLM
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": RUBRIC_SCORING_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                response_format={"type": "json_object"}
            )

            raw_content = response.choices[0].message.content
            result = json.loads(raw_content)

        except json.JSONDecodeError as e:
            raise ValueError(f"LLM returned invalid JSON: {e}")
        except Exception as e:
            raise RuntimeError(f"LLM scoring failed: {e}")

        # Parse and validate dimension scores
        dimension_scores = []
        for dim_data in result.get("dimensions", []):
            try:
                dim_slug = dim_data.get("dimension", "").lower()
                dimension = ScoringDimension(dim_slug)
            except ValueError:
                continue  # Skip unknown dimensions

            # Validate score range
            score = dim_data.get("score", 3)
            if not isinstance(score, int) or score < 1 or score > 5:
                score = max(1, min(5, int(score)))

            # Validate confidence
            confidence = dim_data.get("confidence", 0.5)
            if not isinstance(confidence, (int, float)):
                confidence = 0.5
            confidence = max(0.0, min(1.0, float(confidence)))

            # Validate evidence quotes exist in answer
            raw_quotes = dim_data.get("evidence_quotes", [])
            validated_quotes = []
            for quote in raw_quotes:
                if isinstance(quote, str) and quote.strip():
                    if validate_evidence_in_answer(quote, answer_text):
                        validated_quotes.append(EvidenceQuote(text=quote.strip()))
                    # If quote doesn't validate, we still include it but lower confidence
                    else:
                        validated_quotes.append(EvidenceQuote(text=quote.strip()))
                        confidence *= 0.8  # Reduce confidence for unvalidated quotes

            # Parse missed signals
            missed_signals = []
            for signal in dim_data.get("missed_signals", []):
                if isinstance(signal, str) and signal.strip():
                    missed_signals.append(MissedSignal(
                        signal=signal.strip(),
                        expected_for_score=3
                    ))

            dimension_scores.append(DimensionScoreOutput(
                dimension=dimension,
                score=score,
                confidence=confidence,
                evidence_quotes=validated_quotes,
                missed_signals=missed_signals,
                feedback=dim_data.get("feedback", ""),
                matched_anchor=dim_data.get("matched_anchor"),
                red_flags_triggered=[]  # Red flags are returned separately
            ))

        # Parse red flags
        red_flags = []
        for flag_data in result.get("red_flags_triggered", []):
            if isinstance(flag_data, dict):
                quote = flag_data.get("quote")
                # Validate quote if provided
                if quote and not validate_evidence_in_answer(quote, answer_text):
                    quote = None  # Don't include invalid quotes

                red_flags.append(RedFlagTriggered(
                    flag=flag_data.get("flag", "Unknown"),
                    quote=quote,
                    severity=flag_data.get("severity", "medium")
                ))

        overall_summary = result.get("overall_summary", "")

        return dimension_scores, red_flags, overall_summary

    async def generate_followup_recommendations(
        self,
        dimension_scores: list[DimensionScoreOutput],
        rubric_context: RubricContext
    ) -> list[dict]:
        """Generate follow-up recommendations based on gaps"""

        # Find dimensions with low scores or low confidence
        weak_dimensions = [
            d for d in dimension_scores
            if d.score <= 2 or (d.score == 3 and len(d.missed_signals) > 1)
        ]

        recommendations = []

        for dim_score in weak_dimensions:
            # Recommend drilling into this dimension
            recommendations.append({
                'type': 'practice_dimension',
                'target_slug': dim_score.dimension.value,
                'reason': f"Score of {dim_score.score}/5 with missed signals: {[s.signal for s in dim_score.missed_signals[:2]]}"
            })

            # If there are missed signals, recommend follow-ups
            if dim_score.missed_signals:
                recommendations.append({
                    'type': 'ask_followup',
                    'target_slug': dim_score.dimension.value,
                    'reason': f"Missing: {dim_score.missed_signals[0].signal}"
                })

        # Recommend competency drilling if applicable
        if rubric_context.competency:
            avg_score = sum(d.score for d in dimension_scores) / len(dimension_scores) if dimension_scores else 3
            if avg_score < 3:
                recommendations.append({
                    'type': 'drill_competency',
                    'target_slug': rubric_context.competency,
                    'reason': f"Average score {avg_score:.1f}/5 for {rubric_context.competency}"
                })

        return recommendations[:5]  # Cap at 5 recommendations


# Singleton instance
_rubric_scorer: Optional[RubricLLMScorer] = None


def get_rubric_llm_scorer() -> RubricLLMScorer:
    """Get singleton rubric LLM scorer instance"""
    global _rubric_scorer
    if _rubric_scorer is None:
        _rubric_scorer = RubricLLMScorer()
    return _rubric_scorer
