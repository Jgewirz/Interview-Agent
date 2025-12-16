"""
Interactive Interview Test - LLM + Database Integration

This script provides an interactive CLI to test the full interview flow:
1. Select sector, role, and level
2. Get questions from hybrid generator (DB-first, synthetic-fallback)
3. Answer questions in real-time
4. Get LLM evaluation with detailed scoring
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

from db_connector import get_db
from synthetic_generator import (
    HybridQuestionGenerator,
    QuestionCategory,
    QuestionSource,
    SectorKnowledgeBase,
)
from llm_evaluator import LLMEvaluator, evaluate_response, QuestionCategory as EvalCategory


# Available options
SECTORS = list(SectorKnowledgeBase.SECTORS.keys())
ROLES = {
    "technology": ["software_engineer", "data_scientist", "devops", "product_manager"],
    "healthcare": ["registered_nurse", "physician", "medical_assistant", "healthcare_admin"],
    "finance": ["financial_analyst", "accountant", "investment_banker", "risk_manager"],
    "retail": ["store_manager", "sales_associate", "buyer", "merchandiser"],
    "government": ["policy_analyst", "program_manager", "administrative_officer"],
    "legal": ["paralegal", "attorney", "legal_assistant", "compliance_officer"],
    "education": ["teacher", "administrator", "counselor", "curriculum_developer"],
    "real_estate": ["agent", "property_manager", "appraiser", "broker"],
    "hospitality": ["hotel_manager", "event_coordinator", "chef", "front_desk"],
    "manufacturing": ["production_manager", "quality_engineer", "plant_supervisor"],
    "construction": ["project_manager", "site_supervisor", "estimator", "safety_officer"],
    "logistics": ["logistics_coordinator", "warehouse_manager", "supply_chain_analyst"],
    "media": ["content_producer", "journalist", "social_media_manager", "editor"],
    "nonprofit": ["program_director", "fundraiser", "volunteer_coordinator", "grant_writer"],
}
LEVELS = ["intern", "junior", "mid", "senior", "staff", "principal", "manager", "director"]
CATEGORIES = ["behavioral", "technical", "situational", "general"]


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title: str):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_menu(options: list, prompt: str) -> int:
    """Display a numbered menu and get user selection."""
    print(f"\n{prompt}\n")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    print()

    while True:
        try:
            choice = input("Enter number: ").strip()
            if choice.lower() == 'q':
                return -1
            idx = int(choice) - 1
            if 0 <= idx < len(options):
                return idx
        except ValueError:
            pass
        print("Invalid choice. Try again or 'q' to quit.")


async def run_interactive_interview():
    """Main interactive interview loop."""
    clear_screen()
    print_header("INTERACTIVE INTERVIEW TEST")
    print("\nThis tool tests the LLM + Database integration.")
    print("You'll select a sector, role, and level, then answer interview questions.")
    print("The LLM will evaluate your responses in real-time.")
    print("\nType 'q' at any prompt to quit.")

    # Initialize components
    print("\n--- Initializing ---")
    db = get_db()
    generator = HybridQuestionGenerator()

    # Check connections
    healthy = await db.health_check()
    if not healthy:
        print("ERROR: Database connection failed!")
        return

    stats = await db.get_stats()
    print(f"Database: {stats['total_questions']} questions available")
    print(f"OpenAI API: {'Connected' if os.getenv('OPENAI_API_KEY') else 'NOT SET'}")

    # Step 1: Select Sector
    print_header("STEP 1: Select Sector")
    sector_idx = print_menu(SECTORS, "Choose your industry sector:")
    if sector_idx == -1:
        return
    sector = SECTORS[sector_idx]

    # Show sector info
    sector_info = SectorKnowledgeBase.SECTORS[sector]
    print(f"\n  Selected: {sector.upper()}")
    print(f"  {sector_info.description}")
    competency_names = [c['name'] if isinstance(c, dict) else c for c in sector_info.core_competencies[:3]]
    print(f"  Competencies: {', '.join(competency_names)}...")

    # Step 2: Select Role
    print_header("STEP 2: Select Role")
    available_roles = ROLES.get(sector, ["general"])
    role_idx = print_menu(available_roles, f"Choose a role in {sector}:")
    if role_idx == -1:
        return
    role = available_roles[role_idx]

    # Step 3: Select Level
    print_header("STEP 3: Select Level")
    level_idx = print_menu(LEVELS, "Choose your experience level:")
    if level_idx == -1:
        return
    level = LEVELS[level_idx]

    # Summary
    print_header("INTERVIEW CONFIGURATION")
    print(f"\n  Sector: {sector}")
    print(f"  Role: {role}")
    print(f"  Level: {level}")
    print(f"\n  Competencies to assess:")
    # Extract competency slugs and names
    competency_slugs = [c['slug'] if isinstance(c, dict) else c for c in sector_info.core_competencies]
    for comp in sector_info.core_competencies:
        comp_name = comp['name'] if isinstance(comp, dict) else comp
        print(f"    - {comp_name}")

    input("\nPress Enter to start the interview...")

    # Step 4: Generate and ask questions
    print_header("INTERVIEW SESSION")

    question_count = 5  # Number of questions per session
    used_ids = set()
    results = []

    for q_num in range(1, question_count + 1):
        # Rotate through categories
        category = QuestionCategory(CATEGORIES[(q_num - 1) % len(CATEGORIES)])

        # Get question from hybrid generator
        print(f"\n--- Question {q_num}/{question_count} [{category.value.upper()}] ---\n")

        question, source = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=category,
            competencies=competency_slugs[:2],
            difficulty=3 if level in ["mid", "senior"] else 2,
            exclude_ids=used_ids,
        )

        used_ids.add(question.id)

        # Display question
        source_label = "DB" if source == QuestionSource.DATABASE else "AI"
        print(f"[Source: {source_label}]")
        print(f"\nQ: {question.question_text}\n")

        # Get user response
        print("Your answer (type 'skip' to skip, 'quit' to end):")
        print("-" * 50)

        lines = []
        while True:
            line = input()
            if line.lower() == 'skip':
                lines = []
                break
            if line.lower() == 'quit':
                print("\nEnding interview early...")
                break
            if line == '':
                if lines:  # Empty line after content = done
                    break
            else:
                lines.append(line)

        if line.lower() == 'quit':
            break

        if not lines:
            print("\n  [Skipped]")
            continue

        response = '\n'.join(lines)

        # Evaluate with LLM
        print("\n--- Evaluating Response ---")

        try:
            # Map question category to eval category
            eval_cat = EvalCategory(category.value)

            evaluation, validation = await evaluate_response(
                question_text=question.question_text,
                response_text=response,
                sector=sector,
                role=role,
                level=level,
                category=eval_cat,
                competencies=competency_slugs[:2],
            )

            if validation.valid:
                print(f"\n  Overall Score: {evaluation.overall_score:.1f}/5 ({evaluation.overall_band})")
                print(f"\n  Dimension Scores:")
                for dim in evaluation.scores:
                    bar = "█" * dim.score + "░" * (5 - dim.score)
                    print(f"    {dim.dimension_slug:20} [{bar}] {dim.score}/5")

                print(f"\n  Strengths:")
                for s in evaluation.feedback.strengths[:2]:
                    print(f"    + {s}")

                print(f"\n  Areas to Improve:")
                for i in evaluation.feedback.improvements[:2]:
                    print(f"    - {i}")

                results.append({
                    "question": question.question_text[:50],
                    "category": category.value,
                    "score": evaluation.overall_score,
                    "band": evaluation.overall_band,
                })
            else:
                print(f"\n  [Evaluation Error: {validation.errors}]")

        except Exception as e:
            print(f"\n  [LLM Error: {str(e)[:100]}]")

        if q_num < question_count:
            input("\nPress Enter for next question...")

    # Final Summary
    print_header("INTERVIEW COMPLETE")

    if results:
        avg_score = sum(r["score"] for r in results) / len(results)
        print(f"\n  Questions Answered: {len(results)}/{question_count}")
        print(f"  Average Score: {avg_score:.2f}/5")

        print(f"\n  Question Summary:")
        for i, r in enumerate(results, 1):
            bar = "█" * int(r["score"]) + "░" * (5 - int(r["score"]))
            print(f"    {i}. [{r['category']:12}] [{bar}] {r['score']:.1f} - {r['question']}...")

        # Performance band
        if avg_score >= 4.5:
            band = "EXCEPTIONAL - Ready for interviews!"
        elif avg_score >= 3.5:
            band = "STRONG - Minor improvements needed"
        elif avg_score >= 2.5:
            band = "DEVELOPING - Practice recommended"
        else:
            band = "NEEDS WORK - Focus on fundamentals"

        print(f"\n  Overall Assessment: {band}")
    else:
        print("\n  No questions were answered.")

    # Cleanup
    await db.close()
    print("\n" + "=" * 70)


async def run_quick_test():
    """Quick automated test without user input."""
    print_header("QUICK LLM + DB TEST")

    db = get_db()
    generator = HybridQuestionGenerator()

    # Test configuration
    sector = "technology"
    role = "software_engineer"
    level = "senior"

    print(f"\nConfig: {sector} / {role} / {level}")

    # Generate a question
    print("\n--- Generating Question ---")
    question, source = await generator.get_question(
        sector=sector,
        role=role,
        level=level,
        category=QuestionCategory.BEHAVIORAL,
        competencies=["leadership", "problem_solving"],
        difficulty=3,
    )

    print(f"Source: {source.value}")
    print(f"Question: {question.question_text}")

    # Mock response
    mock_response = """
    In my previous role as a senior developer, I led our team through a critical
    database migration project. The situation was challenging because we had a
    48-hour maintenance window and zero tolerance for data loss.

    My task was to coordinate 5 engineers and ensure the migration completed
    successfully. I created a detailed runbook, set up rollback procedures, and
    established clear communication channels.

    During execution, we encountered an unexpected schema conflict. I quickly
    diagnosed the issue, modified our migration script, and we completed with
    6 hours to spare. The result was zero data loss and 99.9% uptime maintained.
    """

    print(f"\n--- Mock Response ---")
    print(mock_response[:200] + "...")

    # Evaluate
    print(f"\n--- LLM Evaluation ---")
    evaluation, validation = await evaluate_response(
        question_text=question.question_text,
        response_text=mock_response,
        sector=sector,
        role=role,
        level=level,
        category=EvalCategory.BEHAVIORAL,
        competencies=["leadership", "problem_solving"],
    )

    if validation.valid:
        print(f"Score: {evaluation.overall_score:.1f}/5 ({evaluation.overall_band})")
        if evaluation.feedback.strengths:
            print(f"Strengths: {evaluation.feedback.strengths[0]}")
        if evaluation.feedback.improvements:
            print(f"Improve: {evaluation.feedback.improvements[0]}")
    else:
        print(f"Validation errors: {validation.errors}")

    await db.close()
    print("\n[Test Complete]")


def main():
    print("\nInterview Test Options:")
    print("  1. Interactive Interview (answer questions yourself)")
    print("  2. Quick Automated Test (mock responses)")
    print("  q. Quit")

    choice = input("\nSelect option: ").strip().lower()

    if choice == '1':
        asyncio.run(run_interactive_interview())
    elif choice == '2':
        asyncio.run(run_quick_test())
    elif choice == 'q':
        print("Goodbye!")
    else:
        print("Invalid option")


if __name__ == "__main__":
    main()
