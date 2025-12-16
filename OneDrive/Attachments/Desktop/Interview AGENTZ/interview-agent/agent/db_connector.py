"""
Database Connector for Interview Agent LLM System

Provides async database operations for:
- Question retrieval with relevance scoring
- Sector/industry management
- User progress tracking
- Synthetic question storage

Uses asyncpg for async PostgreSQL operations.
"""

import os
import asyncio
import hashlib
from dataclasses import dataclass, field
from typing import Optional, Any
from datetime import datetime
from pathlib import Path
import json

# Try to load environment variables
def load_env():
    """Load environment variables from .env files."""
    env_paths = [
        Path(__file__).parent.parent / ".env",
        Path(__file__).parent / ".env",
    ]
    for env_path in env_paths:
        if env_path.exists():
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        if key and value and key not in os.environ:
                            os.environ[key] = value

load_env()

# Database URL
DATABASE_URL = os.environ.get("DATABASE_URL")


@dataclass
class DBQuestion:
    """Question from database."""
    id: str
    question_text: str
    category: str  # behavioral, technical, situational, general
    difficulty: int
    industry: Optional[str] = None
    competency: Optional[str] = None
    company: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    context: Optional[str] = None
    follow_up_questions: list[str] = field(default_factory=list)
    probe_questions: list[str] = field(default_factory=list)
    ideal_answer_elements: list[str] = field(default_factory=list)
    what_interviewer_looks_for: Optional[str] = None
    red_flags: list[str] = field(default_factory=list)
    job_role_id: Optional[str] = None
    source: Optional[str] = None


@dataclass
class DBIndustry:
    """Industry from database."""
    id: str
    name: str
    description: Optional[str]
    common_roles: list[str]


@dataclass
class DBJobRole:
    """Job role from database."""
    id: str
    slug: str
    name: str
    description: Optional[str]
    industry: Optional[str] = None


@dataclass
class DBLevel:
    """Level from database."""
    id: str
    slug: str
    name: str
    years_experience_min: int
    years_experience_max: int
    difficulty_min: int
    difficulty_max: int


class DatabaseConnector:
    """
    Async database connector for the Interview Agent LLM system.
    """

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or DATABASE_URL
        self._pool = None

    async def connect(self):
        """Create connection pool."""
        if self._pool is not None:
            return

        try:
            import asyncpg
            self._pool = await asyncpg.create_pool(
                self.database_url,
                min_size=1,
                max_size=10,
                command_timeout=60,
            )
            print(f"[DB] Connected to database")
        except ImportError:
            print("[DB] asyncpg not installed. Install with: pip install asyncpg")
            raise
        except Exception as e:
            print(f"[DB] Connection failed: {e}")
            raise

    async def close(self):
        """Close connection pool."""
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def execute(self, query: str, *args) -> str:
        """Execute a query and return status."""
        await self.connect()
        async with self._pool.acquire() as conn:
            return await conn.execute(query, *args)

    async def fetch(self, query: str, *args) -> list[dict]:
        """Fetch multiple rows as dictionaries."""
        await self.connect()
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *args)
            return [dict(row) for row in rows]

    async def fetchone(self, query: str, *args) -> Optional[dict]:
        """Fetch single row as dictionary."""
        await self.connect()
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *args)
            return dict(row) if row else None

    async def fetchval(self, query: str, *args) -> Any:
        """Fetch single value."""
        await self.connect()
        async with self._pool.acquire() as conn:
            return await conn.fetchval(query, *args)

    # =========================================================================
    # STATISTICS & HEALTH CHECK
    # =========================================================================

    async def health_check(self) -> bool:
        """Check database connectivity."""
        try:
            result = await self.fetchval("SELECT 1")
            return result == 1
        except Exception:
            return False

    async def get_stats(self) -> dict:
        """Get database statistics."""
        stats = {}

        # Question counts
        stats["total_questions"] = await self.fetchval(
            "SELECT COUNT(*) FROM questions WHERE is_active = true"
        )

        # Questions by category
        rows = await self.fetch("""
            SELECT question_type, COUNT(*) as count
            FROM questions
            WHERE is_active = true
            GROUP BY question_type
        """)
        stats["by_category"] = {row["question_type"]: row["count"] for row in rows}

        # Questions by industry
        rows = await self.fetch("""
            SELECT industry, COUNT(*) as count
            FROM questions
            WHERE is_active = true AND industry IS NOT NULL
            GROUP BY industry
            ORDER BY count DESC
        """)
        stats["by_industry"] = {row["industry"]: row["count"] for row in rows}

        # Industries
        stats["industries"] = await self.fetchval("SELECT COUNT(*) FROM industries")

        # Job roles
        stats["job_roles"] = await self.fetchval("SELECT COUNT(*) FROM job_roles")

        # Levels
        stats["levels"] = await self.fetchval("SELECT COUNT(*) FROM levels")

        return stats

    # =========================================================================
    # INDUSTRIES
    # =========================================================================

    async def get_industries(self) -> list[DBIndustry]:
        """Get all industries."""
        rows = await self.fetch("""
            SELECT id, name, description, common_roles
            FROM industries
            ORDER BY name
        """)
        return [
            DBIndustry(
                id=str(row["id"]),
                name=row["name"],
                description=row.get("description"),
                common_roles=row.get("common_roles") or [],
            )
            for row in rows
        ]

    async def get_industry_by_name(self, name: str) -> Optional[DBIndustry]:
        """Get industry by name (case-insensitive)."""
        row = await self.fetchone("""
            SELECT id, name, description, common_roles
            FROM industries
            WHERE LOWER(name) = LOWER($1)
        """, name)
        if row:
            return DBIndustry(
                id=str(row["id"]),
                name=row["name"],
                description=row.get("description"),
                common_roles=row.get("common_roles") or [],
            )
        return None

    # =========================================================================
    # JOB ROLES
    # =========================================================================

    async def get_job_roles(self) -> list[DBJobRole]:
        """Get all job roles."""
        rows = await self.fetch("""
            SELECT id, slug, name, description, industry
            FROM job_roles
            ORDER BY name
        """)
        return [
            DBJobRole(
                id=str(row["id"]),
                slug=row["slug"],
                name=row["name"],
                description=row.get("description"),
                industry=row.get("industry"),
            )
            for row in rows
        ]

    async def get_job_role_by_slug(self, slug: str) -> Optional[DBJobRole]:
        """Get job role by slug."""
        row = await self.fetchone("""
            SELECT id, slug, name, description, industry
            FROM job_roles
            WHERE slug = $1
        """, slug)
        if row:
            return DBJobRole(
                id=str(row["id"]),
                slug=row["slug"],
                name=row["name"],
                description=row.get("description"),
                industry=row.get("industry"),
            )
        return None

    # =========================================================================
    # LEVELS
    # =========================================================================

    async def get_levels(self) -> list[DBLevel]:
        """Get all levels."""
        rows = await self.fetch("""
            SELECT id, slug, name, years_experience_min, years_experience_max,
                   difficulty_min, difficulty_max
            FROM levels
            ORDER BY difficulty_min
        """)
        return [
            DBLevel(
                id=str(row["id"]),
                slug=row["slug"],
                name=row["name"],
                years_experience_min=row.get("years_experience_min", 0),
                years_experience_max=row.get("years_experience_max", 99),
                difficulty_min=row.get("difficulty_min", 1),
                difficulty_max=row.get("difficulty_max", 5),
            )
            for row in rows
        ]

    async def get_level_by_slug(self, slug: str) -> Optional[DBLevel]:
        """Get level by slug."""
        row = await self.fetchone("""
            SELECT id, slug, name, years_experience_min, years_experience_max,
                   difficulty_min, difficulty_max
            FROM levels
            WHERE slug = $1
        """, slug)
        if row:
            return DBLevel(
                id=str(row["id"]),
                slug=row["slug"],
                name=row["name"],
                years_experience_min=row.get("years_experience_min", 0),
                years_experience_max=row.get("years_experience_max", 99),
                difficulty_min=row.get("difficulty_min", 1),
                difficulty_max=row.get("difficulty_max", 5),
            )
        return None

    # =========================================================================
    # QUESTIONS - SEARCH & RETRIEVAL
    # =========================================================================

    async def search_questions(
        self,
        industry: Optional[str] = None,
        category: Optional[str] = None,
        competency: Optional[str] = None,
        difficulty_min: int = 1,
        difficulty_max: int = 5,
        tags: Optional[list[str]] = None,
        job_role_id: Optional[str] = None,
        exclude_ids: Optional[set[str]] = None,
        limit: int = 20,
        search_text: Optional[str] = None,
    ) -> list[DBQuestion]:
        """
        Search questions with multiple filters.

        Args:
            industry: Filter by industry name (case-insensitive)
            category: Filter by question_type (behavioral, technical, etc.)
            competency: Filter by competency
            difficulty_min/max: Difficulty range
            tags: Filter by any of these tags
            job_role_id: Filter by specific job role
            exclude_ids: Question IDs to exclude
            limit: Max results
            search_text: Full-text search in question_text

        Returns:
            List of matching questions
        """
        conditions = ["is_active = true"]
        params = []
        param_idx = 1

        if industry:
            conditions.append(f"LOWER(industry) = LOWER(${param_idx})")
            params.append(industry)
            param_idx += 1

        if category:
            conditions.append(f"question_type = ${param_idx}")
            params.append(category)
            param_idx += 1

        if competency:
            conditions.append(f"LOWER(competency) = LOWER(${param_idx})")
            params.append(competency)
            param_idx += 1

        conditions.append(f"difficulty >= ${param_idx}")
        params.append(difficulty_min)
        param_idx += 1

        conditions.append(f"difficulty <= ${param_idx}")
        params.append(difficulty_max)
        param_idx += 1

        if tags:
            conditions.append(f"tags && ${param_idx}")
            params.append(tags)
            param_idx += 1

        if job_role_id:
            conditions.append(f"job_role_id = ${param_idx}::uuid")
            params.append(job_role_id)
            param_idx += 1

        if exclude_ids:
            placeholders = ", ".join(f"${param_idx + i}::uuid" for i in range(len(exclude_ids)))
            conditions.append(f"id NOT IN ({placeholders})")
            params.extend(exclude_ids)
            param_idx += len(exclude_ids)

        if search_text:
            conditions.append(f"question_text ILIKE ${param_idx}")
            params.append(f"%{search_text}%")
            param_idx += 1

        where_clause = " AND ".join(conditions)

        query = f"""
            SELECT id, question_text, question_type, difficulty, industry,
                   competency, company, tags, context, follow_up_questions,
                   probe_questions, ideal_answer_elements, what_interviewer_looks_for,
                   red_flags, job_role_id, source
            FROM questions
            WHERE {where_clause}
            ORDER BY RANDOM()
            LIMIT ${param_idx}
        """
        params.append(limit)

        rows = await self.fetch(query, *params)

        return [self._row_to_question(row) for row in rows]

    async def get_question_by_id(self, question_id: str) -> Optional[DBQuestion]:
        """Get a specific question by ID."""
        row = await self.fetchone("""
            SELECT id, question_text, question_type, difficulty, industry,
                   competency, company, tags, context, follow_up_questions,
                   probe_questions, ideal_answer_elements, what_interviewer_looks_for,
                   red_flags, job_role_id, source
            FROM questions
            WHERE id = $1::uuid
        """, question_id)

        return self._row_to_question(row) if row else None

    async def get_questions_by_category(
        self,
        category: str,
        industry: Optional[str] = None,
        difficulty_min: int = 1,
        difficulty_max: int = 5,
        exclude_ids: Optional[set[str]] = None,
        limit: int = 5,
    ) -> list[DBQuestion]:
        """Get questions of a specific category."""
        return await self.search_questions(
            category=category,
            industry=industry,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            exclude_ids=exclude_ids,
            limit=limit,
        )

    async def get_questions_by_competency(
        self,
        competency: str,
        industry: Optional[str] = None,
        difficulty_min: int = 1,
        difficulty_max: int = 5,
        exclude_ids: Optional[set[str]] = None,
        limit: int = 5,
    ) -> list[DBQuestion]:
        """Get questions targeting a specific competency."""
        return await self.search_questions(
            competency=competency,
            industry=industry,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            exclude_ids=exclude_ids,
            limit=limit,
        )

    def _row_to_question(self, row: dict) -> DBQuestion:
        """Convert database row to DBQuestion."""
        return DBQuestion(
            id=str(row["id"]),
            question_text=row["question_text"],
            category=row["question_type"] or "behavioral",
            difficulty=row["difficulty"] or 3,
            industry=row.get("industry"),
            competency=row.get("competency"),
            company=row.get("company"),
            tags=row.get("tags") or [],
            context=row.get("context"),
            follow_up_questions=self._parse_jsonb(row.get("follow_up_questions")),
            probe_questions=self._parse_jsonb(row.get("probe_questions")),
            ideal_answer_elements=self._parse_jsonb(row.get("ideal_answer_elements")),
            what_interviewer_looks_for=row.get("what_interviewer_looks_for"),
            red_flags=self._parse_jsonb(row.get("red_flags")),
            job_role_id=str(row["job_role_id"]) if row.get("job_role_id") else None,
            source=row.get("source"),
        )

    def _parse_jsonb(self, value) -> list:
        """Parse JSONB value to list."""
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return []
        return []

    # =========================================================================
    # QUESTIONS - INSERT & UPDATE
    # =========================================================================

    async def insert_question(
        self,
        question_text: str,
        category: str,
        difficulty: int,
        industry: Optional[str] = None,
        competency: Optional[str] = None,
        tags: Optional[list[str]] = None,
        context: Optional[str] = None,
        follow_up_questions: Optional[list[str]] = None,
        ideal_answer_elements: Optional[list[str]] = None,
        what_interviewer_looks_for: Optional[str] = None,
        red_flags: Optional[list[str]] = None,
        source: str = "synthetic",
    ) -> str:
        """
        Insert a new question into the database.

        Returns:
            The ID of the inserted question.
        """
        # Generate fingerprint for deduplication
        fingerprint = self._generate_fingerprint(question_text)

        # Check for duplicate
        existing = await self.fetchval("""
            SELECT id FROM questions
            WHERE question_text = $1 OR
                  md5(lower(left(regexp_replace(question_text, '[^a-zA-Z0-9 ?]', '', 'g'), 50))) = $2
            LIMIT 1
        """, question_text, fingerprint)

        if existing:
            return str(existing)

        result = await self.fetchval("""
            INSERT INTO questions (
                question_text, question_type, difficulty, industry, competency,
                tags, context, follow_up_questions, ideal_answer_elements,
                what_interviewer_looks_for, red_flags, source
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8::jsonb, $9::jsonb, $10, $11::jsonb, $12
            )
            RETURNING id
        """,
            question_text,
            category,
            difficulty,
            industry,
            competency,
            tags or [],
            context,
            json.dumps(follow_up_questions or []),
            json.dumps(ideal_answer_elements or []),
            what_interviewer_looks_for,
            json.dumps(red_flags or []),
            source,
        )

        return str(result)

    def _generate_fingerprint(self, text: str) -> str:
        """Generate deduplication fingerprint."""
        # Normalize: lowercase, remove punctuation except ?, first 50 chars
        import re
        normalized = re.sub(r'[^a-zA-Z0-9 ?]', '', text.lower())[:50]
        return hashlib.md5(normalized.encode()).hexdigest()

    # =========================================================================
    # SCORING RUBRICS
    # =========================================================================

    async def get_scoring_rubrics(self, question_id: str) -> list[dict]:
        """Get scoring rubrics for a question."""
        rows = await self.fetch("""
            SELECT dimension, description, weight,
                   level_1_criteria, level_3_criteria, level_5_criteria,
                   level_7_criteria, level_10_criteria
            FROM scoring_rubrics
            WHERE question_id = $1::uuid
        """, question_id)
        return rows

    async def get_scoring_templates(self, template_type: Optional[str] = None) -> list[dict]:
        """Get scoring templates (STAR rubrics, communication rubrics)."""
        if template_type:
            rows = await self.fetch("""
                SELECT name, template_type, dimension, weight,
                       level_1_criteria, level_5_criteria, level_10_criteria
                FROM scoring_templates
                WHERE template_type = $1
            """, template_type)
        else:
            rows = await self.fetch("""
                SELECT name, template_type, dimension, weight,
                       level_1_criteria, level_5_criteria, level_10_criteria
                FROM scoring_templates
            """)
        return rows


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

_db_instance: Optional[DatabaseConnector] = None


def get_db() -> DatabaseConnector:
    """Get or create database connector singleton."""
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseConnector()
    return _db_instance


async def test_connection():
    """Test database connection and print stats."""
    db = get_db()

    print("\n=== Database Connection Test ===\n")

    # Health check
    healthy = await db.health_check()
    print(f"Connection: {'OK' if healthy else 'FAILED'}")

    if not healthy:
        return False

    # Get stats
    stats = await db.get_stats()
    print(f"\nDatabase Statistics:")
    print(f"  Total Questions: {stats['total_questions']}")
    print(f"  Industries: {stats['industries']}")
    print(f"  Job Roles: {stats['job_roles']}")
    print(f"  Levels: {stats['levels']}")

    print(f"\nQuestions by Category:")
    for cat, count in stats.get('by_category', {}).items():
        print(f"  {cat}: {count}")

    print(f"\nQuestions by Industry:")
    for ind, count in list(stats.get('by_industry', {}).items())[:5]:
        print(f"  {ind}: {count}")

    # Test industry query
    industries = await db.get_industries()
    print(f"\nIndustries in Database:")
    for ind in industries:
        print(f"  - {ind.name}")

    # Test question search
    print(f"\nSample Questions:")
    questions = await db.search_questions(limit=3)
    for q in questions:
        print(f"  [{q.category}] {q.question_text[:60]}...")

    await db.close()
    return True


if __name__ == "__main__":
    asyncio.run(test_connection())
