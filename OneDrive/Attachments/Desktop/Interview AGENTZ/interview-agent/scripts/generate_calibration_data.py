#!/usr/bin/env python3
"""
Generate Calibration Data for LLM Training

This script generates calibration examples (Q&A pairs with expert scores)
for training the evaluation LLM. Examples are generated using GPT-4 and
stored in the database for human review.

Usage:
    python scripts/generate_calibration_data.py --sector healthcare
    python scripts/generate_calibration_data.py --sector technology
    python scripts/generate_calibration_data.py --all
"""

import asyncio
import argparse
import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()


# Configuration for calibration generation
CALIBRATION_CONFIGS = {
    "healthcare": [
        {"sector": "healthcare", "role": "medical_assistant", "level": "junior"},
        {"sector": "healthcare", "role": "medical_assistant", "level": "mid"},
        {"sector": "healthcare", "role": "medical_assistant", "level": "senior"},
        {"sector": "healthcare", "role": "registered_nurse", "level": "junior"},
        {"sector": "healthcare", "role": "registered_nurse", "level": "mid"},
        {"sector": "healthcare", "role": "registered_nurse", "level": "senior"},
    ],
    "technology": [
        {"sector": "technology", "role": "software_engineer", "level": "junior"},
        {"sector": "technology", "role": "software_engineer", "level": "mid"},
        {"sector": "technology", "role": "software_engineer", "level": "senior"},
        {"sector": "technology", "role": "product_manager", "level": "mid"},
        {"sector": "technology", "role": "product_manager", "level": "senior"},
    ],
    "sales": [
        {"sector": "sales", "role": "sdr", "level": "junior"},
        {"sector": "sales", "role": "sdr", "level": "mid"},
        {"sector": "sales", "role": "sdr", "level": "senior"},
    ],
    "finance": [
        {"sector": "finance", "role": "financial_analyst", "level": "junior"},
        {"sector": "finance", "role": "financial_analyst", "level": "mid"},
        {"sector": "finance", "role": "financial_analyst", "level": "senior"},
    ],
}


async def generate_for_config(
    generator,
    inserter,
    sector: str,
    role: str,
    level: str,
    examples_per_score: int = 2,
) -> dict:
    """Generate calibration examples for a single role/level configuration."""
    from agent.calibration_generator import CalibrationGenerator

    print(f"\n{'='*60}")
    print(f"Generating: {sector} / {role} / {level}")
    print(f"{'='*60}")

    categories = ["behavioral", "situational", "technical"]
    results = {
        "sector": sector,
        "role": role,
        "level": level,
        "generated": 0,
        "inserted": 0,
        "errors": 0,
    }

    for category in categories:
        print(f"\n  Category: {category}")
        for score in range(1, 6):
            for i in range(examples_per_score):
                try:
                    print(f"    Generating score {score} example {i+1}...", end=" ")
                    example = await generator.generate_calibration_example(
                        sector_slug=sector,
                        role_slug=role,
                        level_slug=level,
                        question_category=category,
                        target_score=score,
                    )
                    results["generated"] += 1
                    print(f"OK (score={example.expert_overall_score})")

                    if inserter:
                        try:
                            example_id = await inserter.insert_example(example)
                            if example_id:
                                results["inserted"] += 1
                                await inserter.add_to_review_queue(example_id)
                        except Exception as e:
                            print(f"    DB Error: {e}")

                    # Rate limiting - avoid overwhelming the API
                    await asyncio.sleep(0.5)

                except Exception as e:
                    print(f"ERROR: {e}")
                    results["errors"] += 1
                    continue

    return results


async def main():
    parser = argparse.ArgumentParser(description="Generate calibration data for LLM training")
    parser.add_argument("--sector", choices=["healthcare", "technology", "sales", "finance", "all"],
                        default="all", help="Which sector to generate for")
    parser.add_argument("--examples-per-score", type=int, default=2,
                        help="Number of examples per score level per category")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate examples but don't insert to database")
    parser.add_argument("--model", default="gpt-4o",
                        help="OpenAI model to use for generation")
    args = parser.parse_args()

    # Check API key
    if not os.environ.get("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable not set")
        sys.exit(1)

    # Import after path setup
    from agent.calibration_generator import CalibrationGenerator, CalibrationDatabaseInserter

    print("=" * 60)
    print("CALIBRATION DATA GENERATOR")
    print("=" * 60)
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Sector: {args.sector}")
    print(f"Examples per score: {args.examples_per_score}")
    print(f"Model: {args.model}")
    print(f"Dry run: {args.dry_run}")
    print("=" * 60)

    generator = CalibrationGenerator(model=args.model, temperature=0.7)
    inserter = None

    if not args.dry_run:
        db_url = os.environ.get("DATABASE_URL")
        if db_url:
            inserter = CalibrationDatabaseInserter(db_url)
            print("Database connection configured")
        else:
            print("WARNING: DATABASE_URL not set, running in dry-run mode")

    # Determine which sectors to generate
    if args.sector == "all":
        sectors_to_generate = list(CALIBRATION_CONFIGS.keys())
    else:
        sectors_to_generate = [args.sector]

    all_results = []

    for sector in sectors_to_generate:
        configs = CALIBRATION_CONFIGS.get(sector, [])
        for config in configs:
            try:
                result = await generate_for_config(
                    generator=generator,
                    inserter=inserter,
                    sector=config["sector"],
                    role=config["role"],
                    level=config["level"],
                    examples_per_score=args.examples_per_score,
                )
                all_results.append(result)
            except Exception as e:
                print(f"ERROR generating for {config}: {e}")
                continue

    # Summary
    print("\n" + "=" * 60)
    print("GENERATION SUMMARY")
    print("=" * 60)

    total_generated = sum(r["generated"] for r in all_results)
    total_inserted = sum(r["inserted"] for r in all_results)
    total_errors = sum(r["errors"] for r in all_results)

    print(f"\nTotal examples generated: {total_generated}")
    print(f"Total examples inserted: {total_inserted}")
    print(f"Total errors: {total_errors}")

    print("\nBy role/level:")
    for r in all_results:
        print(f"  {r['sector']}/{r['role']}/{r['level']}: {r['generated']} generated, {r['inserted']} inserted, {r['errors']} errors")

    print(f"\nEnd time: {datetime.now().isoformat()}")

    if inserter:
        await inserter.close()

    # Expected totals:
    # Per role/level: 3 categories × 5 score levels × 2 examples = 30 examples
    # Healthcare (6 configs): 180 examples
    # Technology (5 configs): 150 examples
    # Total: 330+ examples


if __name__ == "__main__":
    asyncio.run(main())
