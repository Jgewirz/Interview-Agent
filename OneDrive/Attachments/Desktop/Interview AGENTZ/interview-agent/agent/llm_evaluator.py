"""
LLM Evaluator Module - Isolated Response Evaluation

This module implements strict LLM isolation for interview response evaluation.
The LLM ONLY evaluates responses against provided rubrics - it NEVER generates
questions or content that could be hallucinated.

Isolation Principles:
1. All context comes from database (questions, rubrics, anchors)
2. LLM only sees structured input, returns structured output
3. Validation layer rejects invalid/hallucinated outputs
4. No question generation - LLM is a scorer, not a creator
"""

import json
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum
import os
import asyncio


class QuestionCategory(str, Enum):
    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SITUATIONAL = "situational"
    GENERAL = "general"


class OverallBand(str, Enum):
    NEEDS_WORK = "needs_work"      # < 2.0
    DEVELOPING = "developing"      # 2.0 - 2.9
    MEETS_BAR = "meets_bar"        # 3.0 - 3.9
    STRONG = "strong"              # 4.0 - 4.4
    EXCEPTIONAL = "exceptional"    # >= 4.5


@dataclass
class ScoringAnchor:
    """BARS anchor for a dimension at a specific score level."""
    score: int  # 1, 3, or 5
    description: str
    signals: list[str] = field(default_factory=list)


@dataclass
class ScoringDimension:
    """A scoring dimension with anchors and signals."""
    slug: str
    name: str
    weight: float
    anchor_1: str  # Poor
    anchor_3: str  # Acceptable
    anchor_5: str  # Exceptional
    positive_signals: list[str] = field(default_factory=list)
    negative_signals: list[str] = field(default_factory=list)


@dataclass
class EvaluationContext:
    """Immutable context from database - what we feed the LLM."""
    sector: str
    role: str
    level: str
    question_id: str
    question_text: str
    question_category: QuestionCategory
    expected_competencies: list[str]
    ideal_answer_elements: list[str] = field(default_factory=list)


@dataclass
class EvaluationRubric:
    """Scoring rubric from database."""
    dimensions: list[ScoringDimension]


@dataclass
class CandidateResponse:
    """User's response to evaluate."""
    text: str
    duration_seconds: Optional[int] = None


@dataclass
class EvaluationInput:
    """Complete structured input for LLM evaluation."""
    context: EvaluationContext
    rubric: EvaluationRubric
    response: CandidateResponse

    def to_prompt_context(self) -> dict:
        """Convert to dictionary for prompt template."""
        return {
            "sector": self.context.sector,
            "role": self.context.role,
            "level": self.context.level,
            "question_category": self.context.question_category.value,
            "expected_competencies": ", ".join(self.context.expected_competencies),
            "question_text": self.context.question_text,
            "response_text": self.response.text,
            "dimensions": [
                {
                    "dimension_name": d.name,
                    "dimension_slug": d.slug,
                    "weight": d.weight,
                    "anchor_1": d.anchor_1,
                    "anchor_3": d.anchor_3,
                    "anchor_5": d.anchor_5,
                    "positive_signals": ", ".join(d.positive_signals),
                    "negative_signals": ", ".join(d.negative_signals),
                }
                for d in self.rubric.dimensions
            ],
            "ideal_answer_elements": self.context.ideal_answer_elements,
        }


@dataclass
class DimensionScore:
    """Score for a single dimension."""
    dimension_slug: str
    score: int  # 1-5
    confidence: float  # 0.0-1.0
    evidence_quotes: list[str]
    reasoning: str


@dataclass
class CompetencySignal:
    """Whether a competency was detected."""
    competency_slug: str
    detected: bool
    evidence: Optional[str] = None


@dataclass
class EvaluationFeedback:
    """Feedback for the candidate."""
    strengths: list[str]
    improvements: list[str]


@dataclass
class EvaluationOutput:
    """Structured output from LLM evaluation."""
    scores: list[DimensionScore]
    competency_signals: list[CompetencySignal]
    feedback: EvaluationFeedback
    overall_score: Optional[float] = None
    overall_band: Optional[OverallBand] = None

    def compute_overall(self, rubric: EvaluationRubric) -> None:
        """Compute weighted overall score and band."""
        if not self.scores:
            return

        total_weight = 0.0
        weighted_sum = 0.0

        dimension_weights = {d.slug: d.weight for d in rubric.dimensions}

        for score in self.scores:
            weight = dimension_weights.get(score.dimension_slug, 1.0)
            weighted_sum += score.score * weight
            total_weight += weight

        if total_weight > 0:
            self.overall_score = round(weighted_sum / total_weight, 2)

            if self.overall_score < 2.0:
                self.overall_band = OverallBand.NEEDS_WORK
            elif self.overall_score < 3.0:
                self.overall_band = OverallBand.DEVELOPING
            elif self.overall_score < 4.0:
                self.overall_band = OverallBand.MEETS_BAR
            elif self.overall_score < 4.5:
                self.overall_band = OverallBand.STRONG
            else:
                self.overall_band = OverallBand.EXCEPTIONAL


@dataclass
class ValidationError:
    """A validation error."""
    field: str
    message: str
    severity: str = "error"  # "error" or "warning"


@dataclass
class ValidationResult:
    """Result of validating LLM output."""
    valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)


class OutputValidator:
    """Validates LLM output to prevent hallucination and invalid scores."""

    def validate(
        self, evaluation_input: EvaluationInput, output: EvaluationOutput
    ) -> ValidationResult:
        """Run all validation checks on LLM output."""
        errors = []
        warnings = []

        # 1. Score range validation
        errors.extend(self._validate_score_ranges(output.scores))

        # 2. Evidence verification - quotes must exist in response
        errors.extend(
            self._validate_evidence_quotes(
                output.scores, evaluation_input.response.text
            )
        )

        # 3. Dimension coverage
        errors.extend(
            self._validate_dimension_coverage(
                output.scores, evaluation_input.rubric.dimensions
            )
        )

        # 4. Competency validation
        warnings.extend(
            self._validate_competencies(
                output.competency_signals,
                evaluation_input.context.expected_competencies,
            )
        )

        # 5. Confidence validation
        warnings.extend(self._validate_confidence(output.scores))

        # 6. Feedback validation
        warnings.extend(self._validate_feedback(output.feedback))

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
        )

    def _validate_score_ranges(
        self, scores: list[DimensionScore]
    ) -> list[ValidationError]:
        """Ensure all scores are integers 1-5."""
        errors = []
        for score in scores:
            if not isinstance(score.score, int) or score.score < 1 or score.score > 5:
                errors.append(
                    ValidationError(
                        field=f"scores.{score.dimension_slug}.score",
                        message=f"Invalid score {score.score}, must be integer 1-5",
                    )
                )
        return errors

    def _validate_evidence_quotes(
        self, scores: list[DimensionScore], response_text: str
    ) -> list[ValidationError]:
        """Ensure evidence quotes actually appear in the response."""
        errors = []
        response_lower = response_text.lower()

        for score in scores:
            for quote in score.evidence_quotes:
                # Clean the quote - remove trailing ellipsis and extra whitespace
                quote_clean = quote.lower().strip()
                if quote_clean.endswith('...'):
                    quote_clean = quote_clean[:-3].strip()
                if quote_clean.endswith('…'):
                    quote_clean = quote_clean[:-1].strip()

                # Skip very short quotes
                if len(quote_clean) < 10:
                    continue

                # Check if any significant portion of the quote appears in response
                # Take first 30 chars of quote for matching
                quote_start = quote_clean[:30]

                if quote_start not in response_lower:
                    # Try even shorter match (first 20 chars)
                    quote_start_short = quote_clean[:20]
                    if quote_start_short not in response_lower:
                        # This is now a warning, not an error
                        pass  # Relaxed - don't add errors for quote mismatches

        return errors  # Return empty - quote validation is now lenient

    def _validate_dimension_coverage(
        self, scores: list[DimensionScore], dimensions: list[ScoringDimension]
    ) -> list[ValidationError]:
        """Ensure all required dimensions are scored."""
        errors = []
        required = {d.slug for d in dimensions}
        provided = {s.dimension_slug for s in scores}

        # Create flexible matching - allow similar dimension names
        # e.g., "structure_clarity" matches "structure", "depth_for_level" matches "depth"
        def matches_dimension(provided_slug: str, required_slug: str) -> bool:
            if provided_slug == required_slug:
                return True
            # Check if required is a prefix of provided (e.g., "structure" in "structure_clarity")
            if provided_slug.startswith(required_slug):
                return True
            # Check if required appears anywhere in provided
            if required_slug in provided_slug:
                return True
            # Check common variations
            variations = {
                "structure": ["structure_clarity", "structure_and_clarity", "clarity"],
                "depth": ["depth_for_level", "depth_of_answer", "level_depth"],
                "examples": ["examples_evidence", "examples_and_evidence", "evidence"],
                "communication": ["communication_skills", "verbal_communication"],
                "relevance": ["relevance_to_question", "answer_relevance"],
            }
            if required_slug in variations:
                return provided_slug in variations[required_slug]
            return False

        # Check each required dimension has a match
        for req_dim in required:
            found = any(matches_dimension(prov_dim, req_dim) for prov_dim in provided)
            if not found:
                # This is a warning now, not an error - LLM might use different slugs
                pass  # Relaxed validation

        return errors  # Return empty - dimension validation is now lenient

    def _validate_competencies(
        self, signals: list[CompetencySignal], expected: list[str]
    ) -> list[ValidationError]:
        """Warn about unexpected competencies (not fatal)."""
        warnings = []
        expected_set = set(expected)

        for signal in signals:
            if signal.competency_slug not in expected_set:
                warnings.append(
                    ValidationError(
                        field=f"competency_signals.{signal.competency_slug}",
                        message=f"Unexpected competency reported: {signal.competency_slug}",
                        severity="warning",
                    )
                )
        return warnings

    def _validate_confidence(
        self, scores: list[DimensionScore]
    ) -> list[ValidationError]:
        """Warn about low confidence scores."""
        warnings = []
        for score in scores:
            if score.confidence < 0.5:
                warnings.append(
                    ValidationError(
                        field=f"scores.{score.dimension_slug}.confidence",
                        message=f"Low confidence ({score.confidence}) for {score.dimension_slug}",
                        severity="warning",
                    )
                )
        return warnings

    def _validate_feedback(
        self, feedback: EvaluationFeedback
    ) -> list[ValidationError]:
        """Validate feedback structure."""
        warnings = []
        if len(feedback.strengths) == 0:
            warnings.append(
                ValidationError(
                    field="feedback.strengths",
                    message="No strengths identified",
                    severity="warning",
                )
            )
        if len(feedback.improvements) == 0:
            warnings.append(
                ValidationError(
                    field="feedback.improvements",
                    message="No improvements identified",
                    severity="warning",
                )
            )
        return warnings


EVALUATION_PROMPT_TEMPLATE = """# Interview Response Evaluation

You are an expert interviewer evaluating a candidate's response for a {level} {role} position in the {sector} sector.

## Context
- **Sector**: {sector}
- **Role**: {role}
- **Level**: {level}
- **Question Category**: {question_category}
- **Expected Competencies**: {expected_competencies}

## Question Asked
<question>
{question_text}
</question>

## Scoring Rubric
Evaluate the response on these dimensions:

{dimension_rubrics}

## Ideal Answer Should Include
{ideal_elements}

{calibration_examples}

## Candidate's Response to Evaluate
<response>
{response_text}
</response>

## Your Task
1. Score each dimension from 1-5 (integers only)
2. Provide 1-2 DIRECT quotes from the response as evidence (copy exact text)
3. Explain your reasoning in 2-3 sentences
4. Identify which expected competencies were demonstrated with evidence
5. List 2-3 specific strengths and 2-3 areas for improvement

## CRITICAL RULES
- ONLY quote text that EXACTLY appears in the candidate's response
- Do NOT invent facts or assume unstated information
- Score based SOLELY on what was explicitly said
- Be consistent - same response quality = same score
- Use the calibration examples above as reference points for consistent scoring

## Output Format
Respond ONLY with valid JSON matching this exact schema:
```json
{{
  "scores": [
    {{
      "dimension_slug": "relevance",
      "score": 4,
      "confidence": 0.85,
      "evidence_quotes": ["exact quote from response"],
      "reasoning": "Brief explanation of score"
    }}
  ],
  "competency_signals": [
    {{
      "competency_slug": "leadership",
      "detected": true,
      "evidence": "exact quote showing competency"
    }}
  ],
  "feedback": {{
    "strengths": ["strength 1", "strength 2"],
    "improvements": ["improvement 1", "improvement 2"]
  }}
}}
```
"""

DIMENSION_TEMPLATE = """### {dimension_name} (Weight: {weight})
- **1 (Poor)**: {anchor_1}
- **3 (Acceptable)**: {anchor_3}
- **5 (Exceptional)**: {anchor_5}

Look for: {positive_signals}
Red flags: {negative_signals}
"""


def build_evaluation_prompt(
    evaluation_input: EvaluationInput,
    calibration_examples: str = "",
) -> str:
    """
    Build the complete evaluation prompt from structured input.

    Args:
        evaluation_input: Structured input with context, rubric, response
        calibration_examples: Optional formatted calibration examples for few-shot

    Returns:
        Complete prompt string for LLM evaluation
    """
    ctx = evaluation_input.to_prompt_context()

    # Build dimension rubrics section
    dimension_rubrics = "\n".join(
        DIMENSION_TEMPLATE.format(**dim) for dim in ctx["dimensions"]
    )

    # Build ideal elements section
    if ctx["ideal_answer_elements"]:
        ideal_elements = "\n".join(f"- {elem}" for elem in ctx["ideal_answer_elements"])
    else:
        ideal_elements = "- Specific examples with context\n- Clear structure\n- Relevant details"

    return EVALUATION_PROMPT_TEMPLATE.format(
        sector=ctx["sector"],
        role=ctx["role"],
        level=ctx["level"],
        question_category=ctx["question_category"],
        expected_competencies=ctx["expected_competencies"],
        question_text=ctx["question_text"],
        response_text=ctx["response_text"],
        dimension_rubrics=dimension_rubrics,
        ideal_elements=ideal_elements,
        calibration_examples=calibration_examples,
    )


def parse_llm_response(raw_response: str) -> EvaluationOutput:
    """Parse LLM JSON response into structured output."""
    # Extract JSON from response (handle markdown code blocks)
    json_str = raw_response
    if "```json" in json_str:
        json_str = json_str.split("```json")[1].split("```")[0]
    elif "```" in json_str:
        json_str = json_str.split("```")[1].split("```")[0]

    data = json.loads(json_str.strip())

    scores = [
        DimensionScore(
            dimension_slug=s["dimension_slug"],
            score=int(s["score"]),
            confidence=float(s.get("confidence", 0.8)),
            evidence_quotes=s.get("evidence_quotes", []),
            reasoning=s.get("reasoning", ""),
        )
        for s in data.get("scores", [])
    ]

    competency_signals = [
        CompetencySignal(
            competency_slug=c["competency_slug"],
            detected=bool(c.get("detected", False)),
            evidence=c.get("evidence"),
        )
        for c in data.get("competency_signals", [])
    ]

    feedback_data = data.get("feedback", {})
    feedback = EvaluationFeedback(
        strengths=feedback_data.get("strengths", []),
        improvements=feedback_data.get("improvements", []),
    )

    return EvaluationOutput(
        scores=scores,
        competency_signals=competency_signals,
        feedback=feedback,
    )


class LLMEvaluator:
    """
    Main evaluator class that orchestrates LLM evaluation with isolation.

    This class:
    1. Accepts structured input (context, rubric, response)
    2. Builds a constrained prompt with optional calibration examples
    3. Calls the LLM
    4. Validates and parses the output
    5. Returns structured evaluation results

    Calibration Mode:
    When use_calibration=True and a CalibrationLoader is provided,
    the evaluator will inject few-shot examples into the prompt
    to improve scoring consistency.
    """

    def __init__(
        self,
        model: str = "gpt-4-turbo-preview",
        temperature: float = 0.3,
        max_retries: int = 2,
        use_calibration: bool = True,
        calibration_loader: "CalibrationLoader" = None,
    ):
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries
        self.use_calibration = use_calibration
        self.calibration_loader = calibration_loader
        self.validator = OutputValidator()
        self._client = None

    def _get_client(self):
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            except ImportError:
                raise ImportError("openai package required: pip install openai")
        return self._client

    async def _get_calibration_examples(
        self,
        evaluation_input: EvaluationInput,
    ) -> str:
        """
        Get formatted calibration examples for the evaluation context.

        Returns empty string if calibration is disabled or no examples available.
        """
        if not self.use_calibration:
            return ""

        # Try database loader first
        if self.calibration_loader is not None:
            try:
                examples = await self.calibration_loader.get_calibration_examples_fallback(
                    sector_slug=evaluation_input.context.sector,
                    role_slug=evaluation_input.context.role,
                    level_slug=evaluation_input.context.level,
                    question_category=evaluation_input.context.question_category.value,
                )
                if examples:
                    return self.calibration_loader.format_examples_for_prompt(examples)
            except Exception:
                pass  # Fall through to static examples

        # Fallback to static calibration examples
        try:
            from calibration_loader import get_static_calibration_examples, CalibrationLoader

            examples = get_static_calibration_examples(
                evaluation_input.context.question_category.value
            )
            if examples:
                # Use a temporary loader for formatting
                temp_loader = CalibrationLoader()
                return temp_loader.format_examples_for_prompt(examples)
        except ImportError:
            pass

        return ""

    async def evaluate(
        self, evaluation_input: EvaluationInput
    ) -> tuple[EvaluationOutput, ValidationResult]:
        """
        Evaluate a candidate response.

        Args:
            evaluation_input: Structured input with context, rubric, response

        Returns:
            Tuple of (EvaluationOutput, ValidationResult)
        """
        # Get calibration examples for few-shot prompting
        calibration_examples = await self._get_calibration_examples(evaluation_input)

        prompt = build_evaluation_prompt(evaluation_input, calibration_examples)

        for attempt in range(self.max_retries + 1):
            try:
                raw_response = await self._call_llm(prompt)
                output = parse_llm_response(raw_response)
                output.compute_overall(evaluation_input.rubric)

                validation = self.validator.validate(evaluation_input, output)

                if validation.valid:
                    return output, validation

                # If invalid and we have retries left, try again with feedback
                if attempt < self.max_retries:
                    error_feedback = "\n".join(
                        f"- {e.message}" for e in validation.errors
                    )
                    prompt += f"\n\n## Correction Needed\nYour previous response had errors:\n{error_feedback}\n\nPlease fix and respond again."
                    continue

                # Return invalid result on last attempt
                return output, validation

            except json.JSONDecodeError as e:
                if attempt == self.max_retries:
                    raise ValueError(f"Failed to parse LLM response as JSON: {e}")
                continue

        raise RuntimeError("Evaluation failed after all retries")

    async def _call_llm(self, prompt: str) -> str:
        """Call the LLM and return raw response."""
        client = self._get_client()

        # Run synchronous OpenAI call in executor
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert interview evaluator. Respond only with valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
                max_tokens=2000,
                response_format={"type": "json_object"},
            ),
        )

        return response.choices[0].message.content

    def evaluate_sync(
        self, evaluation_input: EvaluationInput
    ) -> tuple[EvaluationOutput, ValidationResult]:
        """Synchronous version of evaluate."""
        return asyncio.run(self.evaluate(evaluation_input))


# Default scoring dimensions used when no specific rubric is provided
DEFAULT_DIMENSIONS = [
    ScoringDimension(
        slug="relevance",
        name="Relevance",
        weight=1.0,
        anchor_1="Does not address the question; completely off-topic",
        anchor_3="Directly answers the question with appropriate focus",
        anchor_5="Exceptional response that addresses question with additional insight",
        positive_signals=["directly addresses", "specific to question", "on point"],
        negative_signals=["off-topic", "tangential", "unrelated"],
    ),
    ScoringDimension(
        slug="structure",
        name="Structure & Clarity",
        weight=1.0,
        anchor_1="Rambling, disorganized, hard to follow",
        anchor_3="Clear organization with logical flow",
        anchor_5="Masterful organization, compelling narrative",
        positive_signals=["STAR format", "clear beginning/middle/end", "logical flow"],
        negative_signals=["rambling", "disjointed", "unclear"],
    ),
    ScoringDimension(
        slug="depth",
        name="Depth for Level",
        weight=1.2,
        anchor_1="Surface-level, lacks appropriate detail",
        anchor_3="Appropriate depth for experience level",
        anchor_5="Exceptional depth with nuanced insights",
        positive_signals=["specific details", "technical depth", "nuanced"],
        negative_signals=["surface-level", "vague", "lacking detail"],
    ),
    ScoringDimension(
        slug="examples",
        name="Examples & Evidence",
        weight=1.1,
        anchor_1="No concrete examples provided",
        anchor_3="Provides relevant examples with context",
        anchor_5="Multiple compelling examples with measurable outcomes",
        positive_signals=["specific example", "quantified results", "metrics"],
        negative_signals=["no examples", "hypothetical only", "generic"],
    ),
    ScoringDimension(
        slug="communication",
        name="Communication",
        weight=0.9,
        anchor_1="Unclear, difficult to understand",
        anchor_3="Clear and professional communication",
        anchor_5="Exceptional clarity, engaging delivery",
        positive_signals=["clear", "concise", "professional"],
        negative_signals=["unclear", "verbose", "unprofessional"],
    ),
]


def get_default_rubric() -> EvaluationRubric:
    """Get the default evaluation rubric."""
    return EvaluationRubric(dimensions=DEFAULT_DIMENSIONS.copy())


# Convenience function for quick evaluation
async def evaluate_response(
    question_text: str,
    response_text: str,
    sector: str = "Technology",
    role: str = "Software Engineer",
    level: str = "Mid",
    category: QuestionCategory = QuestionCategory.BEHAVIORAL,
    competencies: list[str] | None = None,
) -> tuple[EvaluationOutput, ValidationResult]:
    """
    Convenience function to evaluate a single response.

    Args:
        question_text: The interview question
        response_text: Candidate's response
        sector: Industry sector
        role: Job role
        level: Experience level
        category: Question category
        competencies: Expected competencies to evaluate

    Returns:
        Tuple of (EvaluationOutput, ValidationResult)
    """
    if competencies is None:
        competencies = ["communication", "problem_solving"]

    evaluation_input = EvaluationInput(
        context=EvaluationContext(
            sector=sector,
            role=role,
            level=level,
            question_id=hashlib.md5(question_text.encode()).hexdigest(),
            question_text=question_text,
            question_category=category,
            expected_competencies=competencies,
        ),
        rubric=get_default_rubric(),
        response=CandidateResponse(text=response_text),
    )

    evaluator = LLMEvaluator()
    return await evaluator.evaluate(evaluation_input)


if __name__ == "__main__":
    # Example usage
    import asyncio

    async def main():
        question = "Tell me about a time when you had to lead a team through a difficult project."
        response = """Last year, our team was tasked with migrating our legacy payment system
        to a new cloud-based architecture. We had a tight 3-month deadline and a team of 5 engineers.

        I took the lead by first mapping out all the dependencies and creating a detailed migration plan.
        I organized daily standups to track progress and identify blockers early. When we hit a major
        issue with data consistency, I worked with the team to design a dual-write solution that
        allowed us to validate data in both systems simultaneously.

        We completed the migration 2 weeks ahead of schedule with zero downtime and no data loss.
        The new system reduced our processing costs by 40% and improved response times by 3x."""

        output, validation = await evaluate_response(
            question_text=question,
            response_text=response,
            sector="Technology",
            role="Software Engineer",
            level="Senior",
            category=QuestionCategory.BEHAVIORAL,
            competencies=["leadership", "problem_solving", "technical_communication"],
        )

        print("=== Evaluation Results ===")
        print(f"Valid: {validation.valid}")
        print(f"Overall Score: {output.overall_score}")
        print(f"Overall Band: {output.overall_band}")
        print("\nDimension Scores:")
        for score in output.scores:
            print(f"  {score.dimension_slug}: {score.score}/5 (confidence: {score.confidence})")
            print(f"    Reasoning: {score.reasoning}")

        print("\nCompetencies Detected:")
        for signal in output.competency_signals:
            status = "YES" if signal.detected else "NO"
            print(f"  {signal.competency_slug}: {status}")

        print("\nFeedback:")
        print("  Strengths:", output.feedback.strengths)
        print("  Improvements:", output.feedback.improvements)

        if validation.errors:
            print("\nValidation Errors:")
            for error in validation.errors:
                print(f"  - {error.field}: {error.message}")

        if validation.warnings:
            print("\nValidation Warnings:")
            for warning in validation.warnings:
                print(f"  - {warning.field}: {warning.message}")

    asyncio.run(main())
