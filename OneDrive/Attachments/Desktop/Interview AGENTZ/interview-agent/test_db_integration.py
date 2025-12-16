"""
Test Database Integration with LLM System

This script tests the hybrid question generator with real database queries.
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

from db_connector import get_db, test_connection
from synthetic_generator import (
    HybridQuestionGenerator,
    QuestionCategory,
    QuestionSource,
)


async def test_database_question_retrieval():
    """Test retrieving questions from the database."""
    print("\n" + "=" * 70)
    print("  TEST: Database Question Retrieval")
    print("=" * 70)

    generator = HybridQuestionGenerator()

    # Test for different industries
    test_cases = [
        ("technology", "behavioral", ["leadership"]),
        ("healthcare", "situational", ["patient_care"]),
        ("finance", "technical", ["financial_modeling"]),
        ("retail", "general", ["customer_service"]),
    ]

    for sector, category, competencies in test_cases:
        print(f"\n--- Searching: {sector} / {category} ---")

        question, source = await generator.get_question(
            sector=sector,
            role="generic",
            level="mid",
            category=QuestionCategory(category),
            competencies=competencies,
            difficulty=3,
        )

        print(f"Source: {source.value}")
        print(f"Question: {question.question_text[:100]}...")

        if source == QuestionSource.DATABASE:
            print(f"  [From DB] ID: {question.id}")
            print(f"  Industry: {question.sector_slug}")
            if question.followup_questions:
                print(f"  Followups: {question.followup_questions[0][:50]}...")
        else:
            print(f"  [Synthetic] Confidence: {question.generation_confidence}")


async def test_hybrid_behavior():
    """Test hybrid DB-first, synthetic-fallback behavior."""
    print("\n" + "=" * 70)
    print("  TEST: Hybrid Question Generation")
    print("=" * 70)

    generator = HybridQuestionGenerator()

    # Test with common category (should find DB questions)
    print("\n--- Common Category (behavioral) - Should use DB ---")
    question, source = await generator.get_question(
        sector="technology",
        role="software_engineer",
        level="senior",
        category=QuestionCategory.BEHAVIORAL,
        competencies=["leadership", "problem_solving"],
        difficulty=3,
    )

    print(f"Source: {source.value}")
    print(f"Question: {question.question_text[:80]}...")

    # Check relevance score
    search_result = await generator._search_database(
        sector="technology",
        role="software_engineer",
        level="senior",
        category=QuestionCategory.BEHAVIORAL,
        competencies=["leadership"],
        difficulty=3,
        exclude_ids=set(),
    )

    print(f"Questions found: {len(search_result.found_questions)}")
    print(f"Best relevance score: {search_result.best_match_score:.2f}")
    print(f"Recommendation: {search_result.recommendation}")


async def test_question_variety():
    """Test that we get different questions each time."""
    print("\n" + "=" * 70)
    print("  TEST: Question Variety")
    print("=" * 70)

    generator = HybridQuestionGenerator()
    seen_questions = set()
    used_ids = set()

    print("\n--- Generating 5 behavioral questions ---")
    for i in range(5):
        question, source = await generator.get_question(
            sector="technology",
            role="software_engineer",
            level="mid",
            category=QuestionCategory.BEHAVIORAL,
            competencies=["communication"],
            difficulty=3,
            exclude_ids=used_ids,
        )

        # Track used IDs to avoid duplicates
        used_ids.add(question.id)

        short_text = question.question_text[:60]
        is_new = short_text not in seen_questions
        seen_questions.add(short_text)

        status = "NEW" if is_new else "DUPLICATE"
        print(f"  {i+1}. [{source.value}] [{status}] {short_text}...")

    print(f"\nUnique questions: {len(seen_questions)}/5")


async def test_full_interview_script():
    """Test generating a full interview script from database."""
    print("\n" + "=" * 70)
    print("  TEST: Full Interview Script Generation")
    print("=" * 70)

    from synthetic_generator import generate_interview_script

    print("\n--- Generating 10-question interview for Senior Software Engineer ---")

    script = await generate_interview_script(
        sector="technology",
        role="software_engineer",
        level="senior",
        question_count=10,
        focus_competencies=["system_design", "leadership"],
    )

    print(f"\nGenerated {len(script)} questions:\n")

    db_count = 0
    synthetic_count = 0

    for i, q in enumerate(script, 1):
        source_icon = "DB" if q.source == QuestionSource.DATABASE else "AI"
        print(f"{i:2}. [{source_icon}] [{q.category.value:12}] {q.question_text[:55]}...")

        if q.source == QuestionSource.DATABASE:
            db_count += 1
        else:
            synthetic_count += 1

    print(f"\nSources: {db_count} from Database, {synthetic_count} Synthetic")


async def test_industry_specific_questions():
    """Test that we get industry-specific questions."""
    print("\n" + "=" * 70)
    print("  TEST: Industry-Specific Questions")
    print("=" * 70)

    db = get_db()

    industries = ["Healthcare", "Finance", "Technology", "Retail", "Government"]

    for industry in industries:
        questions = await db.search_questions(
            industry=industry,
            limit=3,
        )

        print(f"\n--- {industry} ({len(questions)} found) ---")
        for q in questions[:2]:
            print(f"  [{q.category}] {q.question_text[:60]}...")


async def main():
    print("\n" + "=" * 70)
    print("  DATABASE-CONNECTED LLM SYSTEM TEST")
    print("=" * 70)

    # First, verify database connection
    print("\n--- Verifying Database Connection ---")
    db = get_db()
    healthy = await db.health_check()

    if not healthy:
        print("ERROR: Database connection failed!")
        return 1

    stats = await db.get_stats()
    print(f"Connected! {stats['total_questions']} questions in database")

    # Run tests
    await test_database_question_retrieval()
    await test_hybrid_behavior()
    await test_question_variety()
    await test_industry_specific_questions()
    await test_full_interview_script()

    # Cleanup
    await db.close()

    print("\n" + "=" * 70)
    print("  ALL TESTS COMPLETE")
    print("=" * 70 + "\n")

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
