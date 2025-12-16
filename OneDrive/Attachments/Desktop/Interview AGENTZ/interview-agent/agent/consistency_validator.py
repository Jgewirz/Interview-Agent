"""
Consistency Validator for LLM Scoring

This module validates that the LLM evaluation system produces consistent scores.
It tests:
1. Score consistency - same response gets similar scores across multiple evaluations
2. Calibration accuracy - LLM scores match expert scores within tolerance
3. Dimension alignment - individual dimensions are scored consistently

Target metrics:
- Score variance (σ) ≤ 0.5 for repeated evaluations
- 90% of LLM scores within ±0.5 of expert score
"""

import asyncio
import statistics
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ConsistencyResult:
    """Result of a consistency test."""
    response_text: str
    num_trials: int
    scores: list[float]
    mean_score: float
    std_deviation: float
    is_consistent: bool  # std_dev <= 0.5
    dimension_variances: dict[str, float] = field(default_factory=dict)


@dataclass
class CalibrationAccuracyResult:
    """Result of calibration accuracy test."""
    example_id: str
    expert_score: float
    llm_score: float
    error: float
    within_tolerance: bool  # error <= 0.5
    dimension_errors: dict[str, float] = field(default_factory=dict)


@dataclass
class ValidationReport:
    """Complete validation report."""
    timestamp: datetime
    total_tests: int
    consistency_tests: int
    calibration_tests: int

    # Consistency metrics
    consistency_pass_rate: float
    average_variance: float
    max_variance: float

    # Calibration metrics
    calibration_accuracy: float  # % within tolerance
    mean_error: float
    max_error: float

    # Details
    consistency_results: list[ConsistencyResult] = field(default_factory=list)
    calibration_results: list[CalibrationAccuracyResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "total_tests": self.total_tests,
            "summary": {
                "consistency_pass_rate": f"{self.consistency_pass_rate:.1%}",
                "calibration_accuracy": f"{self.calibration_accuracy:.1%}",
                "average_variance": self.average_variance,
                "mean_error": self.mean_error,
            },
            "passed": self.consistency_pass_rate >= 0.9 and self.calibration_accuracy >= 0.9,
        }


class ConsistencyValidator:
    """
    Validates LLM scoring consistency and calibration accuracy.

    Tests:
    1. Repeated evaluation of same response (variance check)
    2. Evaluation against golden dataset (calibration check)
    """

    def __init__(
        self,
        evaluator=None,
        tolerance: float = 0.5,
        num_trials: int = 3,
    ):
        self.evaluator = evaluator
        self.tolerance = tolerance
        self.num_trials = num_trials

    async def _get_evaluator(self):
        """Get or create evaluator."""
        if self.evaluator is None:
            from llm_evaluator import LLMEvaluator
            self.evaluator = LLMEvaluator(
                model="gpt-4o-mini",  # Use faster model for testing
                temperature=0.3,
                use_calibration=True,
            )
        return self.evaluator

    async def test_consistency(
        self,
        question_text: str,
        response_text: str,
        sector: str = "Technology",
        role: str = "Software Engineer",
        level: str = "Mid",
        category: str = "behavioral",
        num_trials: int = None,
    ) -> ConsistencyResult:
        """
        Test score consistency by evaluating the same response multiple times.

        Args:
            question_text: The interview question
            response_text: Candidate's response
            sector, role, level: Context
            category: Question category
            num_trials: Number of evaluation trials (default self.num_trials)

        Returns:
            ConsistencyResult with variance analysis
        """
        from llm_evaluator import (
            EvaluationInput, EvaluationContext, EvaluationRubric,
            CandidateResponse, QuestionCategory, get_default_rubric
        )
        import hashlib

        if num_trials is None:
            num_trials = self.num_trials

        evaluator = await self._get_evaluator()

        evaluation_input = EvaluationInput(
            context=EvaluationContext(
                sector=sector,
                role=role,
                level=level,
                question_id=hashlib.md5(question_text.encode()).hexdigest(),
                question_text=question_text,
                question_category=QuestionCategory(category),
                expected_competencies=["communication", "problem_solving"],
            ),
            rubric=get_default_rubric(),
            response=CandidateResponse(text=response_text),
        )

        scores = []
        dimension_scores = {}

        for i in range(num_trials):
            try:
                output, validation = await evaluator.evaluate(evaluation_input)
                if output.overall_score is not None:
                    scores.append(output.overall_score)

                    # Track dimension scores
                    for dim_score in output.scores:
                        slug = dim_score.dimension_slug
                        if slug not in dimension_scores:
                            dimension_scores[slug] = []
                        dimension_scores[slug].append(dim_score.score)

                # Small delay between calls
                await asyncio.sleep(0.2)

            except Exception as e:
                print(f"Trial {i+1} failed: {e}")
                continue

        if len(scores) < 2:
            return ConsistencyResult(
                response_text=response_text[:100],
                num_trials=num_trials,
                scores=scores,
                mean_score=scores[0] if scores else 0,
                std_deviation=float('inf'),
                is_consistent=False,
            )

        mean_score = statistics.mean(scores)
        std_dev = statistics.stdev(scores)

        # Calculate dimension variances
        dim_variances = {}
        for slug, vals in dimension_scores.items():
            if len(vals) >= 2:
                dim_variances[slug] = statistics.stdev(vals)

        return ConsistencyResult(
            response_text=response_text[:100],
            num_trials=num_trials,
            scores=scores,
            mean_score=round(mean_score, 2),
            std_deviation=round(std_dev, 2),
            is_consistent=std_dev <= self.tolerance,
            dimension_variances=dim_variances,
        )

    async def test_calibration_accuracy(
        self,
        calibration_examples: list[dict],
    ) -> list[CalibrationAccuracyResult]:
        """
        Test LLM accuracy against golden calibration examples.

        Args:
            calibration_examples: List of dicts with question_text, response_text,
                                  expert_score, expert_dimension_scores

        Returns:
            List of CalibrationAccuracyResult
        """
        from llm_evaluator import (
            EvaluationInput, EvaluationContext, EvaluationRubric,
            CandidateResponse, QuestionCategory, get_default_rubric
        )
        import hashlib

        evaluator = await self._get_evaluator()
        results = []

        for example in calibration_examples:
            try:
                evaluation_input = EvaluationInput(
                    context=EvaluationContext(
                        sector=example.get("sector_slug", "Technology"),
                        role=example.get("role_slug", "Software Engineer"),
                        level=example.get("level_slug", "Mid"),
                        question_id=example.get("id", hashlib.md5(example["question_text"].encode()).hexdigest()),
                        question_text=example["question_text"],
                        question_category=QuestionCategory(example.get("question_category", "behavioral")),
                        expected_competencies=example.get("competencies", ["communication"]),
                    ),
                    rubric=get_default_rubric(),
                    response=CandidateResponse(text=example["response_text"]),
                )

                output, validation = await evaluator.evaluate(evaluation_input)

                expert_score = float(example["expert_score"])
                llm_score = output.overall_score or 0

                error = abs(expert_score - llm_score)

                # Calculate dimension errors
                dim_errors = {}
                expert_dims = example.get("expert_dimension_scores", {})
                if isinstance(expert_dims, list):
                    expert_dims = {d["dimension_slug"]: d["score"] for d in expert_dims}

                for dim_score in output.scores:
                    slug = dim_score.dimension_slug
                    if slug in expert_dims:
                        dim_errors[slug] = abs(expert_dims[slug] - dim_score.score)

                results.append(CalibrationAccuracyResult(
                    example_id=example.get("id", "unknown"),
                    expert_score=expert_score,
                    llm_score=llm_score,
                    error=round(error, 2),
                    within_tolerance=error <= self.tolerance,
                    dimension_errors=dim_errors,
                ))

                await asyncio.sleep(0.3)

            except Exception as e:
                print(f"Calibration test failed for {example.get('id', 'unknown')}: {e}")
                continue

        return results

    async def run_full_validation(
        self,
        test_responses: list[dict] = None,
        calibration_examples: list[dict] = None,
    ) -> ValidationReport:
        """
        Run full validation suite.

        Args:
            test_responses: List of dicts with question_text, response_text, context
            calibration_examples: List of golden calibration examples

        Returns:
            ValidationReport with all results
        """
        # Default test responses if none provided
        if test_responses is None:
            test_responses = DEFAULT_TEST_RESPONSES

        if calibration_examples is None:
            calibration_examples = DEFAULT_CALIBRATION_EXAMPLES

        print("=" * 60)
        print("CONSISTENCY & CALIBRATION VALIDATION")
        print("=" * 60)

        # Run consistency tests
        print("\n📊 Running consistency tests...")
        consistency_results = []
        for i, test in enumerate(test_responses):
            print(f"  Test {i+1}/{len(test_responses)}...", end=" ")
            result = await self.test_consistency(
                question_text=test["question_text"],
                response_text=test["response_text"],
                sector=test.get("sector", "Technology"),
                role=test.get("role", "Software Engineer"),
                level=test.get("level", "Mid"),
                category=test.get("category", "behavioral"),
            )
            consistency_results.append(result)
            status = "✅" if result.is_consistent else "❌"
            print(f"{status} σ={result.std_deviation}")

        # Run calibration tests
        print("\n🎯 Running calibration accuracy tests...")
        calibration_results = await self.test_calibration_accuracy(calibration_examples)
        for i, result in enumerate(calibration_results):
            status = "✅" if result.within_tolerance else "❌"
            print(f"  Example {i+1}: Expert={result.expert_score}, LLM={result.llm_score}, Error={result.error} {status}")

        # Calculate summary metrics
        consistency_pass_rate = sum(1 for r in consistency_results if r.is_consistent) / len(consistency_results) if consistency_results else 0
        avg_variance = statistics.mean([r.std_deviation for r in consistency_results]) if consistency_results else 0
        max_variance = max([r.std_deviation for r in consistency_results]) if consistency_results else 0

        calibration_accuracy = sum(1 for r in calibration_results if r.within_tolerance) / len(calibration_results) if calibration_results else 0
        mean_error = statistics.mean([r.error for r in calibration_results]) if calibration_results else 0
        max_error = max([r.error for r in calibration_results]) if calibration_results else 0

        report = ValidationReport(
            timestamp=datetime.now(),
            total_tests=len(consistency_results) + len(calibration_results),
            consistency_tests=len(consistency_results),
            calibration_tests=len(calibration_results),
            consistency_pass_rate=consistency_pass_rate,
            average_variance=round(avg_variance, 3),
            max_variance=round(max_variance, 3),
            calibration_accuracy=calibration_accuracy,
            mean_error=round(mean_error, 3),
            max_error=round(max_error, 3),
            consistency_results=consistency_results,
            calibration_results=calibration_results,
        )

        # Print summary
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY")
        print("=" * 60)
        print(f"Consistency Pass Rate: {consistency_pass_rate:.1%} (target: 90%)")
        print(f"Average Variance (σ): {avg_variance:.3f} (target: ≤0.5)")
        print(f"Calibration Accuracy: {calibration_accuracy:.1%} (target: 90%)")
        print(f"Mean Error: {mean_error:.3f} (target: ≤0.5)")
        overall_pass = consistency_pass_rate >= 0.9 and calibration_accuracy >= 0.9
        print(f"\nOverall: {'✅ PASS' if overall_pass else '❌ FAIL'}")

        return report

    async def log_to_database(
        self,
        calibration_results: list[CalibrationAccuracyResult],
        model_name: str = "gpt-4o-mini",
    ):
        """Log calibration accuracy results to database for tracking."""
        try:
            import asyncpg
            db_url = os.environ.get("DATABASE_URL")
            if not db_url:
                return

            pool = await asyncpg.create_pool(db_url)
            async with pool.acquire() as conn:
                for result in calibration_results:
                    await conn.execute("""
                        INSERT INTO calibration_accuracy_log (
                            example_id, model_name, expert_score, llm_score,
                            score_error, within_tolerance, dimension_errors
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """,
                        result.example_id,
                        model_name,
                        result.expert_score,
                        result.llm_score,
                        result.error,
                        result.within_tolerance,
                        json.dumps(result.dimension_errors),
                    )
            await pool.close()
        except Exception as e:
            print(f"Failed to log to database: {e}")


# Default test data
DEFAULT_TEST_RESPONSES = [
    {
        "question_text": "Tell me about a time when you had to meet a tight deadline.",
        "response_text": "Last quarter, we had a major product launch deadline that was moved up by two weeks. I organized the team into focused workstreams, identified the critical path items, and we held daily 15-minute standups to track progress. We shipped on time with all core features, though we did defer some nice-to-have improvements to a follow-up release.",
        "sector": "Technology",
        "role": "Software Engineer",
        "level": "Mid",
        "category": "behavioral",
    },
    {
        "question_text": "How do you handle conflicting priorities from different stakeholders?",
        "response_text": "I try to understand everyone's needs and find a compromise.",
        "sector": "Technology",
        "role": "Product Manager",
        "level": "Mid",
        "category": "situational",
    },
    {
        "question_text": "Describe your approach to debugging a complex system issue.",
        "response_text": "First, I reproduce the issue in a controlled environment. Then I analyze logs and metrics to narrow down the problem space. I use binary search debugging - disabling half the components to isolate the issue. Once identified, I create a minimal reproducible case, fix it, and add regression tests. In a recent production incident, this approach helped us identify a race condition in our payment processing system within 30 minutes.",
        "sector": "Technology",
        "role": "Software Engineer",
        "level": "Senior",
        "category": "technical",
    },
]

DEFAULT_CALIBRATION_EXAMPLES = [
    {
        "id": "test_1",
        "question_text": "Tell me about a time you had to handle a difficult coworker.",
        "response_text": "There was someone who was hard to work with. We eventually figured it out.",
        "question_category": "behavioral",
        "sector_slug": "Technology",
        "role_slug": "Software Engineer",
        "level_slug": "Mid",
        "expert_score": 2.0,
        "expert_dimension_scores": [
            {"dimension_slug": "relevance", "score": 3},
            {"dimension_slug": "structure", "score": 2},
            {"dimension_slug": "depth", "score": 1},
            {"dimension_slug": "examples", "score": 2},
        ],
    },
    {
        "id": "test_2",
        "question_text": "Tell me about a time you had to handle a difficult coworker.",
        "response_text": "In my previous role, I worked with a team member who consistently missed deadlines and this was affecting our sprint commitments. I scheduled a one-on-one to understand their situation - it turned out they were overwhelmed with conflicting priorities from two managers. I helped them prioritize by aligning with both managers on expectations. Within two sprints, their delivery improved significantly and our team velocity increased by 20%.",
        "question_category": "behavioral",
        "sector_slug": "Technology",
        "role_slug": "Software Engineer",
        "level_slug": "Mid",
        "expert_score": 4.2,
        "expert_dimension_scores": [
            {"dimension_slug": "relevance", "score": 5},
            {"dimension_slug": "structure", "score": 4},
            {"dimension_slug": "depth", "score": 4},
            {"dimension_slug": "examples", "score": 5},
        ],
    },
]


if __name__ == "__main__":
    async def main():
        validator = ConsistencyValidator(num_trials=3)
        report = await validator.run_full_validation()
        print("\n" + json.dumps(report.to_dict(), indent=2))

    asyncio.run(main())
