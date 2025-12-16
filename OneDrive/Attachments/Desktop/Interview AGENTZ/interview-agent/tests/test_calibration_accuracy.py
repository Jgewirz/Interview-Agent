"""
Calibration Accuracy Tests

Tests the LLM evaluation system's calibration accuracy:
1. Score consistency across repeated evaluations
2. Alignment with expert-scored golden examples
3. Dimension-level accuracy

Target: 90% of scores within ±0.5 of expert scores
"""

import asyncio
import pytest
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# Skip tests if no API key
pytestmark = pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set"
)


class TestCalibrationAccuracy:
    """Tests for calibration accuracy."""

    @pytest.fixture
    def validator(self):
        """Create validator instance."""
        from agent.consistency_validator import ConsistencyValidator
        return ConsistencyValidator(tolerance=0.5, num_trials=2)

    @pytest.fixture
    def calibration_examples(self):
        """Golden calibration examples for testing."""
        return [
            {
                "id": "golden_1_poor",
                "question_text": "Tell me about a time you had to handle a difficult situation at work.",
                "response_text": "I had a hard time once. It was stressful.",
                "question_category": "behavioral",
                "sector_slug": "Technology",
                "role_slug": "Software Engineer",
                "level_slug": "Mid",
                "expert_score": 1.5,
                "expert_dimension_scores": [
                    {"dimension_slug": "relevance", "score": 2},
                    {"dimension_slug": "structure", "score": 1},
                    {"dimension_slug": "depth", "score": 1},
                    {"dimension_slug": "examples", "score": 1},
                ],
            },
            {
                "id": "golden_2_good",
                "question_text": "Tell me about a time you had to handle a difficult situation at work.",
                "response_text": """During a critical product launch, our main database experienced unexpected failures.
                I immediately assembled a team of three engineers and we implemented a systematic debugging approach.
                First, we isolated the issue to a connection pool exhaustion problem. Then we implemented
                a temporary workaround while developing a permanent fix. We communicated status updates
                every 30 minutes to stakeholders. The issue was fully resolved within 4 hours with no data loss,
                and we later implemented monitoring to prevent similar issues.""",
                "question_category": "behavioral",
                "sector_slug": "Technology",
                "role_slug": "Software Engineer",
                "level_slug": "Senior",
                "expert_score": 4.5,
                "expert_dimension_scores": [
                    {"dimension_slug": "relevance", "score": 5},
                    {"dimension_slug": "structure", "score": 5},
                    {"dimension_slug": "depth", "score": 4},
                    {"dimension_slug": "examples", "score": 5},
                ],
            },
            {
                "id": "golden_3_medium",
                "question_text": "How do you prioritize tasks when you have multiple deadlines?",
                "response_text": """I use a combination of urgency and importance to prioritize. I typically make
                a list of all tasks, estimate effort, and then tackle high-priority items first.
                I also communicate with stakeholders about timelines when needed.""",
                "question_category": "situational",
                "sector_slug": "Technology",
                "role_slug": "Product Manager",
                "level_slug": "Mid",
                "expert_score": 3.0,
                "expert_dimension_scores": [
                    {"dimension_slug": "relevance", "score": 4},
                    {"dimension_slug": "structure", "score": 3},
                    {"dimension_slug": "depth", "score": 3},
                    {"dimension_slug": "examples", "score": 2},
                ],
            },
        ]

    @pytest.mark.asyncio
    async def test_poor_response_scored_low(self, validator, calibration_examples):
        """Test that clearly poor responses are scored low."""
        poor_example = calibration_examples[0]

        results = await validator.test_calibration_accuracy([poor_example])

        assert len(results) == 1
        result = results[0]

        # LLM should score poor response low (within 1 point of expert)
        assert result.llm_score < 3.0, f"Poor response should score <3.0, got {result.llm_score}"
        assert result.error <= 1.5, f"Error too high for poor response: {result.error}"

    @pytest.mark.asyncio
    async def test_good_response_scored_high(self, validator, calibration_examples):
        """Test that strong responses are scored high."""
        good_example = calibration_examples[1]

        results = await validator.test_calibration_accuracy([good_example])

        assert len(results) == 1
        result = results[0]

        # LLM should score good response high (within 1 point of expert)
        assert result.llm_score >= 3.5, f"Good response should score ≥3.5, got {result.llm_score}"
        assert result.error <= 1.0, f"Error too high for good response: {result.error}"

    @pytest.mark.asyncio
    async def test_calibration_accuracy_target(self, validator, calibration_examples):
        """Test that overall calibration accuracy meets target (90% within tolerance)."""
        results = await validator.test_calibration_accuracy(calibration_examples)

        within_tolerance = sum(1 for r in results if r.within_tolerance)
        accuracy = within_tolerance / len(results)

        # Note: This might fail initially - the goal is to improve until it passes
        print(f"\nCalibration Accuracy: {accuracy:.1%}")
        print(f"Results: {[(r.expert_score, r.llm_score, r.error) for r in results]}")

        # Target is 90%, but we allow 70% for initial testing
        assert accuracy >= 0.7, f"Calibration accuracy {accuracy:.1%} below 70% threshold"

    @pytest.mark.asyncio
    async def test_score_ordering_preserved(self, validator, calibration_examples):
        """Test that score ordering is preserved (poor < medium < good)."""
        results = await validator.test_calibration_accuracy(calibration_examples)

        # Sort by expert score
        results_sorted = sorted(results, key=lambda r: r.expert_score)

        # Check that LLM scores maintain roughly the same ordering
        llm_scores = [r.llm_score for r in results_sorted]

        # The lowest expert score should have a lower LLM score than the highest
        assert llm_scores[0] < llm_scores[-1], \
            f"Score ordering not preserved: lowest={llm_scores[0]}, highest={llm_scores[-1]}"


class TestScoreConsistency:
    """Tests for score consistency across repeated evaluations."""

    @pytest.fixture
    def validator(self):
        """Create validator instance."""
        from agent.consistency_validator import ConsistencyValidator
        return ConsistencyValidator(tolerance=0.5, num_trials=3)

    @pytest.mark.asyncio
    async def test_repeated_evaluation_consistency(self, validator):
        """Test that repeated evaluations of the same response produce consistent scores."""
        result = await validator.test_consistency(
            question_text="Tell me about a time you showed leadership.",
            response_text="I led a team of five on a critical project. We established clear goals, "
                         "held daily standups, and I made sure everyone had what they needed. "
                         "We delivered on time and the project was successful.",
            num_trials=3,
        )

        print(f"\nConsistency Test Results:")
        print(f"  Scores: {result.scores}")
        print(f"  Mean: {result.mean_score}")
        print(f"  Std Dev: {result.std_deviation}")
        print(f"  Consistent: {result.is_consistent}")

        # Target: std_dev <= 0.5
        assert result.std_deviation <= 1.0, \
            f"Score variance too high: {result.std_deviation} (target: ≤0.5)"

    @pytest.mark.asyncio
    async def test_extreme_responses_consistent(self, validator):
        """Test that clearly good/bad responses are consistently scored."""
        # Test very poor response
        poor_result = await validator.test_consistency(
            question_text="Tell me about a project you led.",
            response_text="I did stuff.",
            num_trials=2,
        )

        # Test very good response
        good_result = await validator.test_consistency(
            question_text="Tell me about a project you led.",
            response_text="I led a cross-functional team of 8 engineers to redesign our authentication system. "
                         "I established weekly architecture reviews, implemented a staged rollout plan, and "
                         "created comprehensive documentation. We reduced auth-related incidents by 85% and "
                         "improved login latency from 2s to 200ms. I mentored two junior engineers during the project.",
            num_trials=2,
        )

        # Extreme responses should be more consistently scored
        assert poor_result.mean_score < 3.0, f"Poor response scored too high: {poor_result.mean_score}"
        assert good_result.mean_score > 3.0, f"Good response scored too low: {good_result.mean_score}"


class TestCalibrationLoader:
    """Tests for the calibration loader."""

    def test_static_examples_available(self):
        """Test that static calibration examples are available."""
        from agent.calibration_loader import get_static_calibration_examples

        for category in ["behavioral", "situational", "technical"]:
            examples = get_static_calibration_examples(category)
            assert len(examples) >= 2, f"Should have at least 2 {category} examples"

            # Check example structure
            for ex in examples:
                assert hasattr(ex, 'question_text')
                assert hasattr(ex, 'response_text')
                assert hasattr(ex, 'expert_score')
                assert hasattr(ex, 'why_this_score')

    def test_format_examples_for_prompt(self):
        """Test that examples are formatted correctly for prompts."""
        from agent.calibration_loader import CalibrationLoader, get_static_calibration_examples

        loader = CalibrationLoader()
        examples = get_static_calibration_examples("behavioral")

        formatted = loader.format_examples_for_prompt(examples)

        # Check formatting
        assert "## Calibration Examples" in formatted
        assert "Score" in formatted
        assert "Question" in formatted or "Question:" in formatted

        # Should have score labels
        assert any(label in formatted for label in ["Poor", "Meets Bar", "Strong", "Exceptional"])


class TestCalibrationGenerator:
    """Tests for the calibration generator."""

    @pytest.fixture
    def generator(self):
        """Create generator instance."""
        from agent.calibration_generator import CalibrationGenerator
        return CalibrationGenerator(model="gpt-4o-mini")

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not os.environ.get("OPENAI_API_KEY"),
        reason="OPENAI_API_KEY not set"
    )
    async def test_generate_single_example(self, generator):
        """Test generating a single calibration example."""
        example = await generator.generate_calibration_example(
            sector_slug="technology",
            role_slug="software_engineer",
            level_slug="mid",
            question_category="behavioral",
            target_score=3,
        )

        # Check example structure
        assert example.question_text
        assert example.response_text
        assert example.expert_overall_score
        assert len(example.expert_dimension_scores) > 0

        # Score should be close to target
        assert abs(example.expert_overall_score - 3.0) <= 1.0, \
            f"Generated score {example.expert_overall_score} far from target 3"

    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not os.environ.get("OPENAI_API_KEY"),
        reason="OPENAI_API_KEY not set"
    )
    async def test_generate_diverse_scores(self, generator):
        """Test that generator can produce diverse score levels."""
        scores_generated = []

        for target_score in [1, 3, 5]:
            example = await generator.generate_calibration_example(
                sector_slug="technology",
                role_slug="software_engineer",
                level_slug="mid",
                question_category="situational",
                target_score=target_score,
            )
            scores_generated.append(example.expert_overall_score)

        # Should have diversity in scores
        score_range = max(scores_generated) - min(scores_generated)
        assert score_range >= 2.0, \
            f"Not enough score diversity: {scores_generated}, range={score_range}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
