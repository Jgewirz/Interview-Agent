"""
Migration Runner for Interview Agent
Runs SQL migrations against Neon PostgreSQL in order
"""

import os
import sys
import asyncio
import asyncpg
from pathlib import Path
from dotenv import load_dotenv

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
MIGRATIONS_DIR = Path(__file__).parent.parent / "sql" / "migrations"


async def get_connection():
    """Create database connection"""
    return await asyncpg.connect(DATABASE_URL)


async def run_migration(conn, migration_file: Path):
    """Run a single migration file"""
    print(f"Running migration: {migration_file.name}")

    sql = migration_file.read_text(encoding="utf-8")

    try:
        await conn.execute(sql)
        print(f"  [OK] {migration_file.name} completed successfully")
        return True
    except Exception as e:
        print(f"  [FAIL] {migration_file.name} failed: {e}")
        return False


async def run_all_migrations():
    """Run all migrations in order"""
    print("=" * 50)
    print("Interview Agent - Database Migration Runner")
    print("=" * 50)
    print(f"\nConnecting to database...")

    try:
        conn = await get_connection()
        print("[OK] Connected to Neon PostgreSQL\n")
    except Exception as e:
        print(f"[FAIL] Failed to connect: {e}")
        return False

    # Get all migration files sorted by name
    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    if not migration_files:
        print("No migration files found!")
        await conn.close()
        return False

    print(f"Found {len(migration_files)} migration files:\n")

    success_count = 0
    fail_count = 0

    for migration_file in migration_files:
        success = await run_migration(conn, migration_file)
        if success:
            success_count += 1
        else:
            fail_count += 1

    await conn.close()

    print("\n" + "=" * 50)
    print(f"Migration Summary:")
    print(f"  [OK] Successful: {success_count}")
    print(f"  [FAIL] Failed: {fail_count}")
    print("=" * 50)

    return fail_count == 0


async def verify_schema():
    """Verify that all tables were created"""
    print("\n" + "=" * 50)
    print("Verifying Schema...")
    print("=" * 50)

    conn = await get_connection()

    expected_tables = [
        "job_roles",
        "question_categories",
        "questions",
        "scoring_rubrics",
        "ideal_answers",
        "users",
        "interview_sessions",
        "responses",
        "response_scores",
        "user_category_progress",
        "progress_history",
        "user_achievements",
        # Migration 008
        "levels",
        "role_templates",
        "tags",
        "question_tags",
        "followups",
        # Migration 009
        "interview_transcripts",
        "interview_flows",
        "transcript_segments",
        "learned_interview_patterns",
        "interviewer_phrases",
        # Migration 010 (enhanced scoring)
        "scoring_dimensions",
        "bars_anchors",
        "competency_rubrics",
        "session_aggregations",
        "practice_recommendations",
        "rubric_versions",
        # Migration 011 (source provenance)
        "sources",
        "source_fetch_log"
    ]

    for table in expected_tables:
        result = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = $1)",
            table
        )
        status = "[OK]" if result else "[MISSING]"
        print(f"  {status} {table}")

    # Count seed data
    print("\nSeed Data Counts:")

    job_count = await conn.fetchval("SELECT COUNT(*) FROM job_roles")
    category_count = await conn.fetchval("SELECT COUNT(*) FROM question_categories")
    question_count = await conn.fetchval("SELECT COUNT(*) FROM questions")
    rubric_count = await conn.fetchval("SELECT COUNT(*) FROM scoring_rubrics")

    print(f"  - Job Roles: {job_count}")
    print(f"  - Categories: {category_count}")
    print(f"  - Questions: {question_count}")
    print(f"  - Scoring Rubrics: {rubric_count}")

    await conn.close()


if __name__ == "__main__":
    async def main():
        success = await run_all_migrations()
        if success:
            await verify_schema()

    asyncio.run(main())
