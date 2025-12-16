"""
Database Inserter with Deduplication
Inserts collected questions into Neon PostgreSQL with smart deduplication
"""

import os
import re
import json
import hashlib
import asyncio
from typing import Optional, Union
from dataclasses import dataclass
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


@dataclass
class UnifiedQuestion:
    """Unified question format from any source"""
    question_text: str
    answer_text: Optional[str]
    category: str  # behavioral, technical, situational, general
    job_role: Optional[str]
    difficulty: int
    source: str
    technology: Optional[str] = None
    competency: Optional[str] = None
    company: Optional[str] = None
    follow_ups: Optional[list] = None
    tags: Optional[list] = None
    # Source provenance tracking (migration 010)
    source_id: Optional[str] = None      # UUID from sources table
    original_id: Optional[str] = None    # ID from source system
    is_derived: bool = False             # True if we transformed/summarized


class QuestionDeduplicator:
    """Handles question deduplication logic"""

    @staticmethod
    def normalize_question(text: str) -> str:
        """Normalize question text for comparison"""
        # Convert to lowercase
        text = text.lower()
        # Remove punctuation except ?
        text = re.sub(r'[^\w\s?]', '', text)
        # Normalize whitespace
        text = ' '.join(text.split())
        # Remove common filler words
        filler_words = ['please', 'can you', 'could you', 'would you', 'tell me about', 'describe']
        for word in filler_words:
            text = text.replace(word, '')
        return text.strip()

    @staticmethod
    def generate_fingerprint(text: str) -> str:
        """Generate a fingerprint hash for deduplication"""
        normalized = QuestionDeduplicator.normalize_question(text)
        # Take first 50 characters of normalized text (captures essence)
        truncated = normalized[:50]
        return hashlib.md5(truncated.encode()).hexdigest()

    @staticmethod
    def are_similar(q1: str, q2: str, threshold: float = 0.8) -> bool:
        """Check if two questions are similar using simple word overlap"""
        words1 = set(QuestionDeduplicator.normalize_question(q1).split())
        words2 = set(QuestionDeduplicator.normalize_question(q2).split())

        if not words1 or not words2:
            return False

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return (intersection / union) >= threshold


class DatabaseInserter:
    """Inserts questions into the database with deduplication"""

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None
        self.existing_fingerprints = set()
        self.job_role_cache = {}
        self.category_cache = {}
        self.source_cache = {}  # source_type:source_name -> id

    async def connect(self):
        """Create connection pool"""
        self.pool = await asyncpg.create_pool(self.database_url)
        await self._load_caches()
        print("[DB] Connected and caches loaded")

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()

    async def _load_caches(self):
        """Load existing data for deduplication and mapping"""
        async with self.pool.acquire() as conn:
            # Load job roles
            rows = await conn.fetch("SELECT id, name FROM job_roles")
            self.job_role_cache = {row['name'].lower(): row['id'] for row in rows}

            # Load categories
            rows = await conn.fetch("SELECT id, name FROM question_categories")
            self.category_cache = {row['name'].lower(): row['id'] for row in rows}

            # Load sources (migration 010)
            try:
                rows = await conn.fetch("SELECT id, source_type, source_name FROM sources WHERE is_active = true")
                self.source_cache = {f"{row['source_type']}:{row['source_name']}": row['id'] for row in rows}
                print(f"  Loaded {len(self.source_cache)} sources")
            except Exception:
                # sources table may not exist yet (pre-migration 010)
                self.source_cache = {}
                print("  [INFO] Sources table not found (migration 010 not yet applied)")

            # Load existing question fingerprints
            rows = await conn.fetch("SELECT question_text FROM questions")
            for row in rows:
                fp = QuestionDeduplicator.generate_fingerprint(row['question_text'])
                self.existing_fingerprints.add(fp)

            print(f"  Loaded {len(self.job_role_cache)} job roles")
            print(f"  Loaded {len(self.category_cache)} categories")
            print(f"  Loaded {len(self.existing_fingerprints)} existing question fingerprints")

    def _get_job_role_id(self, role_name: Optional[str]) -> Optional[str]:
        """Get job role ID from name"""
        if not role_name:
            return None
        return self.job_role_cache.get(role_name.lower())

    def _get_source_id_from_string(self, source_str: str) -> Optional[str]:
        """
        Get source ID from the source string (e.g., 'kaggle:dataset_name').
        Falls back to None if sources table doesn't exist or source not found.
        """
        if not self.source_cache or not source_str:
            return None

        # Parse source string format "type:name" (e.g., "kaggle:interview_questions")
        if ':' in source_str:
            source_type, source_name = source_str.split(':', 1)
        else:
            # Try to infer type from common patterns
            source_type = source_str.lower()
            source_name = source_str

        # Try exact match first
        cache_key = f"{source_type}:{source_name}"
        if cache_key in self.source_cache:
            return self.source_cache[cache_key]

        # Try partial match on source type (for curated sources)
        for key, source_id in self.source_cache.items():
            if key.startswith(source_type + ':'):
                return source_id

        return None

    # Map various category names to our standard 4 categories
    CATEGORY_MAP = {
        'behavioral': 'behavioral',
        'technical': 'technical',
        'situational': 'situational',
        'general': 'general',
        'product': 'situational',
        'analytical': 'technical',
        'case': 'situational',
        'estimation': 'technical',
        'roleplay': 'situational',
    }

    def _get_category_id(self, category_name: str) -> Optional[str]:
        """Get category ID from name"""
        normalized = self.CATEGORY_MAP.get(category_name.lower(), 'general')
        return self.category_cache.get(normalized)

    def _normalize_question_type(self, category_name: str) -> str:
        """Normalize question type to match DB constraint"""
        return self.CATEGORY_MAP.get(category_name.lower(), 'general')

    def _estimate_time(self, question: UnifiedQuestion) -> int:
        """Estimate response time in seconds"""
        if question.category == 'technical':
            if question.difficulty >= 4:
                return 180  # 3 minutes for hard technical
            return 120  # 2 minutes for normal technical
        elif question.category == 'behavioral':
            return 150  # 2.5 minutes for STAR format
        elif question.category == 'situational':
            return 120  # 2 minutes
        return 90  # 1.5 minutes default

    def _build_tags(self, question: UnifiedQuestion) -> list:
        """Build tags array for the question"""
        tags = []

        if question.technology:
            tags.append(question.technology.lower())

        if question.competency:
            tags.append(question.competency.lower().replace(' ', '-'))

        if question.company:
            tags.append(question.company.lower())

        if question.tags:
            tags.extend([t.lower() for t in question.tags])

        return list(set(tags))  # Deduplicate

    async def insert_question(self, question: UnifiedQuestion) -> bool:
        """Insert a single question with deduplication"""
        # Check fingerprint
        fingerprint = QuestionDeduplicator.generate_fingerprint(question.question_text)
        if fingerprint in self.existing_fingerprints:
            return False  # Duplicate

        # Get IDs
        job_role_id = self._get_job_role_id(question.job_role)
        category_id = self._get_category_id(question.category)

        if not category_id:
            print(f"  [WARN] Unknown category: {question.category}")
            category_id = self.category_cache.get('general')

        # Build question data
        tags = self._build_tags(question)
        estimated_time = self._estimate_time(question)
        follow_ups = question.follow_ups or []
        question_type = self._normalize_question_type(question.category)

        # Convert to JSON strings for JSONB columns
        follow_ups_json = json.dumps(follow_ups)

        # Get source_id from question or parse from source string
        source_id = question.source_id
        if not source_id and question.source:
            source_id = self._get_source_id_from_string(question.source)

        async with self.pool.acquire() as conn:
            try:
                # Check if source columns exist (migration 010)
                has_source_columns = self.source_cache is not None and len(self.source_cache) > 0

                if has_source_columns and source_id:
                    await conn.execute("""
                        INSERT INTO questions (
                            job_role_id, category_id, question_text, question_type,
                            difficulty, estimated_time_seconds, follow_up_questions, tags,
                            source_id, original_id, is_derived
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8, $9, $10, $11)
                    """,
                        job_role_id,
                        category_id,
                        question.question_text,
                        question_type,
                        question.difficulty,
                        estimated_time,
                        follow_ups_json,
                        tags,
                        source_id,
                        question.original_id,
                        question.is_derived
                    )
                else:
                    # Fallback for pre-migration 010
                    await conn.execute("""
                        INSERT INTO questions (
                            job_role_id, category_id, question_text, question_type,
                            difficulty, estimated_time_seconds, follow_up_questions, tags
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)
                    """,
                        job_role_id,
                        category_id,
                        question.question_text,
                        question_type,
                        question.difficulty,
                        estimated_time,
                        follow_ups_json,
                        tags
                    )

                # Add fingerprint to cache
                self.existing_fingerprints.add(fingerprint)
                return True

            except Exception as e:
                print(f"  [ERROR] Failed to insert: {e}")
                return False

    async def insert_batch(self, questions: list[UnifiedQuestion]) -> dict:
        """Insert a batch of questions with deduplication"""
        stats = {
            'total': len(questions),
            'inserted': 0,
            'duplicates': 0,
            'errors': 0
        }

        for question in questions:
            try:
                if await self.insert_question(question):
                    stats['inserted'] += 1
                else:
                    stats['duplicates'] += 1
            except Exception as e:
                stats['errors'] += 1

        return stats

    async def get_stats(self) -> dict:
        """Get current database statistics"""
        async with self.pool.acquire() as conn:
            total = await conn.fetchval("SELECT COUNT(*) FROM questions")
            by_category = await conn.fetch("""
                SELECT qc.name, COUNT(*) as count
                FROM questions q
                JOIN question_categories qc ON q.category_id = qc.id
                GROUP BY qc.name
            """)
            by_role = await conn.fetch("""
                SELECT COALESCE(jr.name, 'General') as name, COUNT(*) as count
                FROM questions q
                LEFT JOIN job_roles jr ON q.job_role_id = jr.id
                GROUP BY jr.name
                ORDER BY count DESC
            """)
            by_difficulty = await conn.fetch("""
                SELECT difficulty, COUNT(*) as count
                FROM questions
                GROUP BY difficulty
                ORDER BY difficulty
            """)

        return {
            'total': total,
            'by_category': {row['name']: row['count'] for row in by_category},
            'by_role': {row['name']: row['count'] for row in by_role},
            'by_difficulty': {row['difficulty']: row['count'] for row in by_difficulty}
        }


# Test
if __name__ == "__main__":
    async def test():
        inserter = DatabaseInserter()
        await inserter.connect()

        # Test insertion
        test_questions = [
            UnifiedQuestion(
                question_text="Test question: What is your greatest strength?",
                answer_text=None,
                category="general",
                job_role=None,
                difficulty=2,
                source="test"
            ),
            UnifiedQuestion(
                question_text="Test: Explain binary search algorithm.",
                answer_text="Binary search divides the search space in half each iteration.",
                category="technical",
                job_role="Software Engineer",
                difficulty=3,
                source="test",
                technology="Algorithms"
            )
        ]

        stats = await inserter.insert_batch(test_questions)
        print(f"\nInsertion stats: {stats}")

        # Get overall stats
        db_stats = await inserter.get_stats()
        print(f"\nDatabase stats:")
        print(f"  Total questions: {db_stats['total']}")
        print(f"  By category: {db_stats['by_category']}")

        await inserter.close()

    asyncio.run(test())
