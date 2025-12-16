"""
Test Enhanced Question Generation - Healthcare Scenarios

Tests the improved synthetic generator with role-native, task-anchored questions
specifically for healthcare roles like Medical Assistant.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add agent directory to path
sys.path.insert(0, str(Path(__file__).parent / "agent"))

# Load environment
def load_env():
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key.strip(), value.strip())

load_env()

from synthetic_generator import (
    HybridQuestionGenerator,
    QuestionCategory,
    QuestionSource,
    SectorKnowledgeBase,
    SECTOR_SPECIFIC_GUIDANCE,
    ROLE_SPECIFIC_GUIDANCE,
    LEVEL_CALIBRATION,
)


def print_header(title: str):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


async def test_healthcare_medical_assistant():
    """Test generation for Healthcare / Medical Assistant / Mid-level."""
    print_header("TEST: Healthcare Medical Assistant (Mid-Level)")

    generator = HybridQuestionGenerator()

    # Configuration matching the user's guidance document
    sector = "healthcare"
    role = "medical_assistant"
    level = "mid"

    print(f"\nConfig: {sector} / {role} / {level}")

    # Show what guidance will be used
    print(f"\n--- Sector Guidance Available ---")
    if sector in SECTOR_SPECIFIC_GUIDANCE:
        print(f"  [YES] Healthcare-specific guidance loaded")
    else:
        print(f"  [NO] Using default guidance")

    print(f"\n--- Role Guidance Available ---")
    if role in ROLE_SPECIFIC_GUIDANCE:
        print(f"  [YES] Medical Assistant role guidance loaded")
        print(f"  Key focus areas:")
        guidance = ROLE_SPECIFIC_GUIDANCE[role]
        # Extract bullet points
        for line in guidance.split('\n'):
            if line.strip().startswith('- **'):
                print(f"    {line.strip()}")
    else:
        print(f"  [NO] Using default guidance")

    print(f"\n--- Level Calibration ---")
    if level in LEVEL_CALIBRATION:
        print(f"  Mid-level calibration:")
        for line in LEVEL_CALIBRATION[level].strip().split('\n'):
            if line.strip().startswith('-'):
                print(f"    {line.strip()}")

    # Get healthcare sector competencies
    sector_info = SectorKnowledgeBase.SECTORS.get(sector)
    if sector_info:
        competency_slugs = [c['slug'] if isinstance(c, dict) else c for c in sector_info.core_competencies[:2]]
    else:
        competency_slugs = ["patient_care", "clinical_judgment"]

    print(f"\n--- Generating Questions ---")

    # Test different question categories
    categories = [
        QuestionCategory.SITUATIONAL,
        QuestionCategory.BEHAVIORAL,
        QuestionCategory.TECHNICAL,
    ]

    for category in categories:
        print(f"\n  [{category.value.upper()}]")

        question, source = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=category,
            competencies=competency_slugs,
            difficulty=3,
        )

        source_label = "DB" if source == QuestionSource.DATABASE else "SYNTHETIC"
        print(f"  Source: {source_label}")
        print(f"  Question: {question.question_text}")

        if source == QuestionSource.SYNTHETIC:
            print(f"  Confidence: {question.generation_confidence}")
            if question.ideal_answer_elements:
                print(f"  Ideal answer elements:")
                for elem in question.ideal_answer_elements[:2]:
                    print(f"    - {elem}")


async def test_comparison_generic_vs_specific():
    """Compare question quality with and without specific guidance."""
    print_header("COMPARISON: Generic vs Role-Specific Questions")

    generator = HybridQuestionGenerator()

    # Test 1: Technology / Software Engineer (has guidance)
    print("\n--- Technology / Software Engineer (Senior) ---")
    q1, s1 = await generator.get_question(
        sector="technology",
        role="software_engineer",
        level="senior",
        category=QuestionCategory.SITUATIONAL,
        competencies=["system_design", "debugging"],
        difficulty=4,
    )
    print(f"  Source: {s1.value}")
    print(f"  Q: {q1.question_text}")

    # Test 2: Healthcare / Medical Assistant (has specific guidance)
    print("\n--- Healthcare / Medical Assistant (Mid) ---")
    q2, s2 = await generator.get_question(
        sector="healthcare",
        role="medical_assistant",
        level="mid",
        category=QuestionCategory.SITUATIONAL,
        competencies=["patient_care", "documentation"],
        difficulty=3,
    )
    print(f"  Source: {s2.value}")
    print(f"  Q: {q2.question_text}")

    # Test 3: Finance / Financial Analyst (has guidance)
    print("\n--- Finance / Financial Analyst (Junior) ---")
    q3, s3 = await generator.get_question(
        sector="finance",
        role="financial_analyst",
        level="junior",
        category=QuestionCategory.TECHNICAL,
        competencies=["financial_modeling", "data_analysis"],
        difficulty=2,
    )
    print(f"  Source: {s3.value}")
    print(f"  Q: {q3.question_text}")


async def test_level_calibration():
    """Test that questions are properly calibrated for different levels."""
    print_header("TEST: Level Calibration")

    generator = HybridQuestionGenerator()

    sector = "healthcare"
    role = "registered_nurse"

    levels = ["junior", "mid", "senior"]

    for level in levels:
        print(f"\n--- {level.upper()} Level ---")

        question, source = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=QuestionCategory.SITUATIONAL,
            competencies=["patient_assessment", "clinical_judgment"],
            difficulty=2 if level == "junior" else 3 if level == "mid" else 4,
        )

        print(f"  Source: {source.value}")
        print(f"  Q: {question.question_text}")

        # Show level-specific expectations
        if level in LEVEL_CALIBRATION:
            print(f"  Expected level traits:")
            cal = LEVEL_CALIBRATION[level].strip().split('\n')[0]
            print(f"    {cal.strip()}")


async def main():
    print("\n" + "=" * 70)
    print("  ENHANCED QUESTION GENERATION TEST")
    print("  Testing role-native, task-anchored questions")
    print("=" * 70)

    # Run tests
    await test_healthcare_medical_assistant()
    await test_comparison_generic_vs_specific()
    await test_level_calibration()

    print("\n" + "=" * 70)
    print("  ALL TESTS COMPLETE")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
