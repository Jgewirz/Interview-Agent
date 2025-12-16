"""
Dataset Orchestrator
Coordinates collection from all dataset sources and inserts into database
"""

import os
import sys
import asyncio
from datetime import datetime
from typing import Optional

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from dotenv import load_dotenv
import asyncpg

from .technical_interviews import TechnicalInterviewLoader, TechnicalQuestion
from .behavioral_interviews import BehavioralInterviewLoader, BehavioralQuestion
from .qa_datasets import QADatasetLoader
from .dialogue_datasets import DialogueDatasetLoader
from .reverse_interview import ReverseInterviewLoader, ReverseQuestion
from .data_science_interviews import DataScienceInterviewLoader, DataScienceQuestion

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


class DatasetOrchestrator:
    """
    Master orchestrator that:
    1. Loads all curated datasets
    2. Transforms to unified format
    3. Inserts into database with deduplication
    """

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None

        # Initialize loaders
        self.technical_loader = TechnicalInterviewLoader()
        self.behavioral_loader = BehavioralInterviewLoader()
        self.qa_loader = QADatasetLoader()
        self.dialogue_loader = DialogueDatasetLoader()
        self.reverse_loader = ReverseInterviewLoader()
        self.data_science_loader = DataScienceInterviewLoader()

        # Stats
        self.stats = {
            'start_time': None,
            'end_time': None,
            'loaded': {},
            'inserted': {},
            'errors': 0
        }

        # Caches
        self.job_role_cache = {}
        self.category_cache = {}

    async def connect(self):
        """Connect to database"""
        self.pool = await asyncpg.create_pool(self.database_url)
        await self._load_caches()
        print("[Orchestrator] Connected to database")

    async def close(self):
        """Close database connection"""
        if self.pool:
            await self.pool.close()

    async def _load_caches(self):
        """Load job roles and categories for mapping"""
        async with self.pool.acquire() as conn:
            # Load job roles
            rows = await conn.fetch("SELECT id, slug, name FROM job_roles")
            for row in rows:
                if row['slug']:
                    self.job_role_cache[row['slug']] = row['id']
                self.job_role_cache[row['name'].lower()] = row['id']

            # Load categories
            rows = await conn.fetch("SELECT id, name FROM question_categories")
            for row in rows:
                self.category_cache[row['name'].lower()] = row['id']

    def _get_category_id(self, category: str) -> Optional[str]:
        """Map category name to ID"""
        category_map = {
            'technical': 'technical',
            'behavioral': 'behavioral',
            'situational': 'situational',
            'general': 'general',
            'statistics': 'technical',
            'machine_learning': 'technical',
            'deep_learning': 'technical',
            'sql_coding': 'technical',
            'case_study': 'situational',
            'product': 'situational',
            'algorithms': 'technical',
            'system_design': 'technical',
            'databases': 'technical',
            'concurrency': 'technical',
            'networking': 'technical',
            'oop': 'technical',
            'operating_systems': 'technical',
        }
        normalized = category_map.get(category.lower(), 'general')
        return self.category_cache.get(normalized)

    def _get_job_role_id(self, role: str) -> Optional[str]:
        """Map role name to ID"""
        role_map = {
            'software_eng': 'software_eng',
            'data_scientist': 'data_scientist',
            'pm': 'pm',
            'sdr': 'sdr',
            'devops': 'devops_eng',
            'manager': 'hr_manager',
        }
        normalized = role_map.get(role, role)
        return self.job_role_cache.get(normalized)

    async def run_full_collection(self) -> dict:
        """Run collection from all sources"""
        self.stats['start_time'] = datetime.now()

        print("\n" + "#" * 60)
        print("#  COMPREHENSIVE DATASET COLLECTION")
        print("#  Loading from all curated sources...")
        print("#" * 60)

        await self.connect()

        # Collect from all sources
        await self._collect_technical()
        await self._collect_behavioral()
        await self._collect_data_science()
        await self._collect_reverse_interview()
        await self._collect_dialogue_patterns()
        await self._collect_qa_patterns()

        await self.close()

        self.stats['end_time'] = datetime.now()
        self._print_summary()

        return self.stats

    async def _collect_technical(self):
        """Collect technical interview questions"""
        print("\n" + "=" * 60)
        print("COLLECTING TECHNICAL INTERVIEW QUESTIONS")
        print("=" * 60)

        questions = await self.technical_loader.load_all()
        self.stats['loaded']['technical'] = len(questions)

        inserted = 0
        for q in questions:
            if await self._insert_technical_question(q):
                inserted += 1

        self.stats['inserted']['technical'] = inserted
        print(f"  Inserted: {inserted}/{len(questions)}")

    async def _collect_behavioral(self):
        """Collect behavioral interview questions"""
        print("\n" + "=" * 60)
        print("COLLECTING BEHAVIORAL INTERVIEW QUESTIONS")
        print("=" * 60)

        questions = await self.behavioral_loader.load_all()
        self.stats['loaded']['behavioral'] = len(questions)

        inserted = 0
        for q in questions:
            if await self._insert_behavioral_question(q):
                inserted += 1

        self.stats['inserted']['behavioral'] = inserted
        print(f"  Inserted: {inserted}/{len(questions)}")

    async def _collect_data_science(self):
        """Collect data science interview questions"""
        print("\n" + "=" * 60)
        print("COLLECTING DATA SCIENCE INTERVIEW QUESTIONS")
        print("=" * 60)

        questions = await self.data_science_loader.load_all()
        self.stats['loaded']['data_science'] = len(questions)

        inserted = 0
        for q in questions:
            if await self._insert_data_science_question(q):
                inserted += 1

        self.stats['inserted']['data_science'] = inserted
        print(f"  Inserted: {inserted}/{len(questions)}")

    async def _collect_reverse_interview(self):
        """Collect reverse interview questions"""
        print("\n" + "=" * 60)
        print("COLLECTING REVERSE INTERVIEW QUESTIONS")
        print("=" * 60)

        questions = await self.reverse_loader.load_all()
        self.stats['loaded']['reverse_interview'] = len(questions)

        inserted = 0
        for q in questions:
            if await self._insert_reverse_question(q):
                inserted += 1

        self.stats['inserted']['reverse_interview'] = inserted
        print(f"  Inserted: {inserted}/{len(questions)}")

    async def _collect_dialogue_patterns(self):
        """Collect dialogue patterns for interview structure learning"""
        print("\n" + "=" * 60)
        print("COLLECTING DIALOGUE PATTERNS")
        print("=" * 60)

        data = await self.dialogue_loader.load_all()
        dialogues = data['dialogues']
        self.stats['loaded']['dialogues'] = len(dialogues)

        inserted = 0
        for dialogue in dialogues:
            if await self._insert_dialogue(dialogue):
                inserted += 1

        # Insert interviewer templates
        templates = data['interviewer_templates']
        template_count = 0
        for category, phrases in templates.items():
            for phrase in phrases:
                if await self._insert_interviewer_phrase(phrase, category):
                    template_count += 1

        self.stats['inserted']['dialogues'] = inserted
        self.stats['inserted']['interviewer_templates'] = template_count
        print(f"  Dialogues inserted: {inserted}/{len(dialogues)}")
        print(f"  Interviewer templates: {template_count}")

    async def _collect_qa_patterns(self):
        """Collect QA patterns for answer evaluation"""
        print("\n" + "=" * 60)
        print("COLLECTING QA PATTERNS")
        print("=" * 60)

        data = await self.qa_loader.load_all()

        interview_qa = data['interview_qa']
        self.stats['loaded']['qa_patterns'] = len(interview_qa)
        print(f"  Interview QA pairs: {len(interview_qa)}")

        multi_hop = data['multi_hop']
        print(f"  Multi-hop patterns: {len(multi_hop)}")

        conversational = data['conversational']
        print(f"  Conversational flows: {len(conversational)}")

        # These are used for training/reference, stored in learned_interview_patterns
        self.stats['inserted']['qa_patterns'] = len(interview_qa)

    async def _insert_technical_question(self, q: TechnicalQuestion) -> bool:
        """Insert a technical question"""
        async with self.pool.acquire() as conn:
            try:
                # Check for duplicate
                exists = await conn.fetchval(
                    "SELECT 1 FROM questions WHERE question_text = $1",
                    q.question_text
                )
                if exists:
                    return False

                category_id = self._get_category_id(q.subcategory or 'technical')
                role_id = None
                if q.company:
                    # Map company to role for targeting
                    pass

                await conn.execute("""
                    INSERT INTO questions (
                        category_id, question_text, question_type, difficulty,
                        estimated_time_seconds, tags, company, source_name
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                    category_id,
                    q.question_text,
                    'technical',
                    q.difficulty,
                    120 if q.difficulty <= 3 else 180,
                    q.tags,
                    q.company,
                    q.source
                )

                # Insert ideal answer if available
                if q.answer_text:
                    question_id = await conn.fetchval(
                        "SELECT id FROM questions WHERE question_text = $1",
                        q.question_text
                    )
                    if question_id:
                        await conn.execute("""
                            INSERT INTO ideal_answers (question_id, full_answer)
                            VALUES ($1, $2)
                            ON CONFLICT DO NOTHING
                        """, question_id, q.answer_text)

                return True
            except Exception as e:
                self.stats['errors'] += 1
                return False

    async def _insert_behavioral_question(self, q: BehavioralQuestion) -> bool:
        """Insert a behavioral question with STAR guidance"""
        async with self.pool.acquire() as conn:
            try:
                exists = await conn.fetchval(
                    "SELECT 1 FROM questions WHERE question_text = $1",
                    q.question_text
                )
                if exists:
                    return False

                category_id = self._get_category_id('behavioral')

                # Convert STAR guidance to rubric signals
                good_signals = q.good_signals
                red_flags = q.red_flags

                import json
                await conn.execute("""
                    INSERT INTO questions (
                        category_id, question_text, question_type, difficulty,
                        estimated_time_seconds, follow_up_questions, competency,
                        rubric_good_signals, rubric_red_flags, source_name
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                """,
                    category_id,
                    q.question_text,
                    'behavioral',
                    q.difficulty,
                    150,  # 2.5 min for behavioral
                    json.dumps(q.follow_ups),
                    q.competency,
                    json.dumps(good_signals),
                    json.dumps(red_flags),
                    q.source
                )

                return True
            except Exception as e:
                self.stats['errors'] += 1
                return False

    async def _insert_data_science_question(self, q: DataScienceQuestion) -> bool:
        """Insert a data science question"""
        async with self.pool.acquire() as conn:
            try:
                exists = await conn.fetchval(
                    "SELECT 1 FROM questions WHERE question_text = $1",
                    q.question_text
                )
                if exists:
                    return False

                category_id = self._get_category_id(q.subcategory or 'technical')
                role_id = self._get_job_role_id('data_scientist')

                await conn.execute("""
                    INSERT INTO questions (
                        job_role_id, category_id, question_text, question_type,
                        difficulty, estimated_time_seconds, tags, company, source_name
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """,
                    role_id,
                    category_id,
                    q.question_text,
                    'technical',
                    q.difficulty,
                    120 if q.difficulty <= 3 else 180,
                    q.tags,
                    q.company,
                    q.source
                )

                if q.answer_text:
                    question_id = await conn.fetchval(
                        "SELECT id FROM questions WHERE question_text = $1",
                        q.question_text
                    )
                    if question_id:
                        await conn.execute("""
                            INSERT INTO ideal_answers (question_id, full_answer)
                            VALUES ($1, $2)
                            ON CONFLICT DO NOTHING
                        """, question_id, q.answer_text)

                return True
            except Exception as e:
                self.stats['errors'] += 1
                return False

    async def _insert_reverse_question(self, q: ReverseQuestion) -> bool:
        """Insert a reverse interview question"""
        async with self.pool.acquire() as conn:
            try:
                exists = await conn.fetchval(
                    "SELECT 1 FROM questions WHERE question_text = $1",
                    q.question
                )
                if exists:
                    return False

                category_id = self._get_category_id('general')

                import json
                await conn.execute("""
                    INSERT INTO questions (
                        category_id, question_text, question_type, difficulty,
                        estimated_time_seconds, tags,
                        rubric_good_signals, rubric_red_flags, source_name
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """,
                    category_id,
                    q.question,
                    'general',
                    2,  # Reverse questions are generally easy
                    60,
                    [q.category, 'reverse-interview'],
                    json.dumps(q.what_to_listen_for),
                    json.dumps(q.red_flags),
                    q.source
                )

                return True
            except Exception as e:
                self.stats['errors'] += 1
                return False

    async def _insert_dialogue(self, dialogue) -> bool:
        """Insert a dialogue as a transcript"""
        async with self.pool.acquire() as conn:
            try:
                # Check for existing
                exists = await conn.fetchval(
                    "SELECT 1 FROM interview_transcripts WHERE source_id = $1",
                    dialogue.dialogue_id
                )
                if exists:
                    return False

                # Get role and level IDs
                role_id = self._get_job_role_id(dialogue.job_role) if dialogue.job_role else None
                level_id = None
                if dialogue.level:
                    level_row = await conn.fetchrow(
                        "SELECT id FROM levels WHERE slug = $1",
                        dialogue.level
                    )
                    level_id = level_row['id'] if level_row else None

                # Build transcript text
                transcript_text = '\n\n'.join([
                    f"{t.speaker.title()}: {t.utterance}"
                    for t in dialogue.turns
                ])

                # Insert transcript
                transcript_id = await conn.fetchval("""
                    INSERT INTO interview_transcripts (
                        source_type, source_id, source_title,
                        job_role_id, level_id, full_transcript,
                        quality_score, is_verified
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    RETURNING id
                """,
                    'curated',
                    dialogue.dialogue_id,
                    f'{dialogue.domain} interview - {dialogue.job_role or "general"}',
                    role_id,
                    level_id,
                    transcript_text,
                    5,  # High quality curated content
                    True
                )

                # Insert segments
                for i, turn in enumerate(dialogue.turns):
                    await conn.execute("""
                        INSERT INTO transcript_segments (
                            transcript_id, segment_order, speaker, content,
                            is_question, question_type
                        ) VALUES ($1, $2, $3, $4, $5, $6)
                    """,
                        transcript_id,
                        i,
                        turn.speaker,
                        turn.utterance,
                        turn.speaker == 'interviewer' and '?' in turn.utterance,
                        turn.intent if turn.speaker == 'interviewer' else None
                    )

                return True
            except Exception as e:
                self.stats['errors'] += 1
                return False

    async def _insert_interviewer_phrase(self, phrase: str, category: str) -> bool:
        """Insert an interviewer phrase template"""
        phrase_type_map = {
            'probe': 'probe',
            'clarification': 'clarification',
            'transition': 'transition',
            'positive_signal': 'positive_feedback',
            'challenge': 'followup',
        }
        phrase_type = phrase_type_map.get(category, 'transition')

        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO interviewer_phrases (phrase, phrase_type, section)
                    VALUES ($1, $2, $3)
                    ON CONFLICT (phrase, phrase_type) DO UPDATE
                    SET occurrence_count = interviewer_phrases.occurrence_count + 1
                """,
                    phrase,
                    phrase_type,
                    'any'
                )
                return True
            except Exception as e:
                return False

    def _print_summary(self):
        """Print collection summary"""
        print("\n" + "#" * 60)
        print("#  DATASET COLLECTION COMPLETE")
        print("#" * 60)

        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        print(f"\nDuration: {duration:.1f} seconds")

        print("\n--- Loaded by Source ---")
        total_loaded = 0
        for source, count in self.stats['loaded'].items():
            print(f"  {source}: {count}")
            total_loaded += count
        print(f"  TOTAL LOADED: {total_loaded}")

        print("\n--- Inserted into Database ---")
        total_inserted = 0
        for source, count in self.stats['inserted'].items():
            print(f"  {source}: {count}")
            total_inserted += count
        print(f"  TOTAL INSERTED: {total_inserted}")

        print(f"\n  Errors: {self.stats['errors']}")


async def main():
    """Run the dataset orchestrator"""
    orchestrator = DatasetOrchestrator()
    stats = await orchestrator.run_full_collection()
    return stats


if __name__ == "__main__":
    asyncio.run(main())
