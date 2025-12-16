"""
Transcript Database Inserter
Inserts interview transcripts and extracted patterns into the database
"""

import os
import json
import asyncio
from typing import Optional
from dataclasses import asdict
import asyncpg
from dotenv import load_dotenv

from .interview_transcript_collector import (
    InterviewTranscript,
    TranscriptSegment,
    InterviewFlow,
    CuratedInterviewTemplates
)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


class TranscriptDatabaseInserter:
    """Inserts interview transcripts and related data into the database"""

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None
        self.job_role_cache = {}
        self.level_cache = {}

    async def connect(self):
        """Create connection pool"""
        self.pool = await asyncpg.create_pool(self.database_url)
        await self._load_caches()
        print("[TranscriptDB] Connected and caches loaded")

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()

    async def _load_caches(self):
        """Load job roles and levels for mapping"""
        async with self.pool.acquire() as conn:
            # Load job roles
            rows = await conn.fetch("SELECT id, slug, name FROM job_roles")
            for row in rows:
                self.job_role_cache[row['slug']] = row['id']
                self.job_role_cache[row['name'].lower()] = row['id']

            # Load levels
            rows = await conn.fetch("SELECT id, slug, name FROM levels")
            for row in rows:
                self.level_cache[row['slug']] = row['id']
                self.level_cache[row['name'].lower()] = row['id']

            print(f"  Loaded {len(self.job_role_cache)} job roles")
            print(f"  Loaded {len(self.level_cache)} levels")

    def _get_job_role_id(self, role: Optional[str]) -> Optional[str]:
        """Get job role ID from slug or name"""
        if not role:
            return None
        return self.job_role_cache.get(role) or self.job_role_cache.get(role.lower())

    def _get_level_id(self, level: Optional[str]) -> Optional[str]:
        """Get level ID from slug or name"""
        if not level:
            return None
        return self.level_cache.get(level) or self.level_cache.get(level.lower())

    async def insert_transcript(self, transcript: InterviewTranscript) -> Optional[str]:
        """Insert a complete interview transcript with flow and segments"""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                try:
                    # 1. Insert main transcript
                    transcript_id = await conn.fetchval("""
                        INSERT INTO interview_transcripts (
                            source_type, source_id, source_url, source_title,
                            job_role_id, level_id, company_style, industry,
                            full_transcript, duration_seconds, quality_score,
                            published_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
                        ON CONFLICT DO NOTHING
                        RETURNING id
                    """,
                        transcript.source_type,
                        transcript.source_id,
                        transcript.source_url,
                        transcript.source_title,
                        self._get_job_role_id(transcript.job_role),
                        self._get_level_id(transcript.level),
                        transcript.company_style,
                        transcript.industry,
                        transcript.full_transcript,
                        transcript.duration_seconds,
                        transcript.quality_score,
                        transcript.published_at
                    )

                    if not transcript_id:
                        print(f"  [SKIP] Transcript already exists: {transcript.source_id}")
                        return None

                    # 2. Insert flow analysis
                    flow_id = None
                    if transcript.flow:
                        flow_id = await conn.fetchval("""
                            INSERT INTO interview_flows (
                                transcript_id, total_questions, duration_minutes,
                                interviewer_style, warmup_pct, core_pct, depth_pct, wrapup_pct,
                                behavioral_count, technical_count, situational_count, general_count,
                                avg_question_duration_seconds, followup_frequency,
                                transition_style, extraction_confidence
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16)
                            RETURNING id
                        """,
                            transcript_id,
                            transcript.flow.total_questions,
                            transcript.flow.duration_minutes,
                            transcript.flow.interviewer_style,
                            transcript.flow.warmup_pct,
                            transcript.flow.core_pct,
                            transcript.flow.depth_pct,
                            transcript.flow.wrapup_pct,
                            transcript.flow.behavioral_count,
                            transcript.flow.technical_count,
                            transcript.flow.situational_count,
                            transcript.flow.general_count,
                            transcript.flow.avg_question_duration_seconds,
                            transcript.flow.followup_frequency,
                            transcript.flow.transition_style,
                            transcript.flow.extraction_confidence
                        )

                    # 3. Insert segments
                    for segment in transcript.segments:
                        await conn.execute("""
                            INSERT INTO transcript_segments (
                                transcript_id, flow_id, segment_order, section,
                                speaker, content, is_question, question_type,
                                start_time_seconds, end_time_seconds, duration_seconds
                            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                        """,
                            transcript_id,
                            flow_id,
                            segment.segment_order,
                            segment.section,
                            segment.speaker,
                            segment.content,
                            segment.is_question,
                            segment.question_type,
                            segment.start_time_seconds,
                            segment.end_time_seconds or (
                                (segment.start_time_seconds + segment.duration_seconds)
                                if segment.start_time_seconds and segment.duration_seconds else None
                            ),
                            segment.duration_seconds
                        )

                    return transcript_id

                except Exception as e:
                    print(f"  [ERROR] Failed to insert transcript: {e}")
                    raise

    async def insert_interview_pattern(
        self,
        role_slug: str,
        level_slug: str,
        pattern_name: str,
        structure: dict,
        company_style: str = None,
        description: str = None,
        confidence: float = 0.8
    ) -> Optional[str]:
        """Insert a learned interview pattern"""
        async with self.pool.acquire() as conn:
            try:
                pattern_id = await conn.fetchval("""
                    INSERT INTO learned_interview_patterns (
                        job_role_id, level_id, company_style,
                        pattern_name, description, structure,
                        confidence_score
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                    ON CONFLICT DO NOTHING
                    RETURNING id
                """,
                    self._get_job_role_id(role_slug),
                    self._get_level_id(level_slug),
                    company_style,
                    pattern_name,
                    description,
                    json.dumps(structure),
                    confidence
                )
                return pattern_id
            except Exception as e:
                print(f"  [ERROR] Failed to insert pattern: {e}")
                return None

    async def insert_interviewer_phrase(
        self,
        phrase: str,
        phrase_type: str,
        section: str = 'any'
    ) -> bool:
        """Insert an interviewer phrase (upsert on occurrence_count)"""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO interviewer_phrases (phrase, phrase_type, section, occurrence_count)
                    VALUES ($1, $2, $3, 1)
                    ON CONFLICT (phrase, phrase_type) DO UPDATE
                    SET occurrence_count = interviewer_phrases.occurrence_count + 1
                """,
                    phrase,
                    phrase_type,
                    section
                )
                return True
            except Exception as e:
                print(f"  [ERROR] Failed to insert phrase: {e}")
                return False

    async def insert_batch_transcripts(self, transcripts: list[InterviewTranscript]) -> dict:
        """Insert a batch of transcripts"""
        stats = {
            'total': len(transcripts),
            'inserted': 0,
            'skipped': 0,
            'errors': 0
        }

        for transcript in transcripts:
            try:
                result = await self.insert_transcript(transcript)
                if result:
                    stats['inserted'] += 1
                else:
                    stats['skipped'] += 1
            except Exception:
                stats['errors'] += 1

        return stats

    async def seed_curated_patterns(self) -> dict:
        """Seed database with curated interview patterns"""
        templates = CuratedInterviewTemplates()
        stats = {'patterns': 0, 'phrases': 0, 'transcripts': 0}

        print("\n[TranscriptDB] Seeding curated patterns...")

        for (role_slug, level_slug), template in templates.TEMPLATES.items():
            # Insert pattern
            pattern_id = await self.insert_interview_pattern(
                role_slug=role_slug,
                level_slug=level_slug,
                pattern_name=f'{role_slug}_{level_slug}_default',
                structure=template['structure'],
                description=f'Default interview structure for {role_slug} {level_slug} level',
                confidence=1.0
            )
            if pattern_id:
                stats['patterns'] += 1
                print(f"  [OK] Pattern: {role_slug} {level_slug}")

            # Insert transition phrases
            for phrase in template['structure'].get('transitions', []):
                if await self.insert_interviewer_phrase(phrase, 'transition'):
                    stats['phrases'] += 1

            # Insert followup triggers
            for phrase in template['structure'].get('followup_triggers', []):
                if await self.insert_interviewer_phrase(phrase, 'followup'):
                    stats['phrases'] += 1

            # Insert sample transcript
            sample = templates.get_sample_transcript(role_slug, level_slug)
            if sample:
                result = await self.insert_transcript(sample)
                if result:
                    stats['transcripts'] += 1

        return stats

    async def get_stats(self) -> dict:
        """Get current transcript database statistics"""
        async with self.pool.acquire() as conn:
            transcript_count = await conn.fetchval("SELECT COUNT(*) FROM interview_transcripts")
            flow_count = await conn.fetchval("SELECT COUNT(*) FROM interview_flows")
            segment_count = await conn.fetchval("SELECT COUNT(*) FROM transcript_segments")
            pattern_count = await conn.fetchval("SELECT COUNT(*) FROM learned_interview_patterns")
            phrase_count = await conn.fetchval("SELECT COUNT(*) FROM interviewer_phrases")

            # By source type
            by_source = await conn.fetch("""
                SELECT source_type, COUNT(*) as count
                FROM interview_transcripts
                GROUP BY source_type
            """)

            # By role/level
            by_role_level = await conn.fetch("""
                SELECT
                    COALESCE(jr.slug, 'unknown') as role,
                    COALESCE(l.slug, 'unknown') as level,
                    COUNT(*) as count
                FROM interview_transcripts t
                LEFT JOIN job_roles jr ON t.job_role_id = jr.id
                LEFT JOIN levels l ON t.level_id = l.id
                GROUP BY jr.slug, l.slug
            """)

        return {
            'transcripts': transcript_count,
            'flows': flow_count,
            'segments': segment_count,
            'patterns': pattern_count,
            'phrases': phrase_count,
            'by_source': {row['source_type']: row['count'] for row in by_source},
            'by_role_level': {f"{row['role']}_{row['level']}": row['count'] for row in by_role_level}
        }


class InterviewPatternLearner:
    """Learns interview patterns from collected transcripts"""

    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def learn_patterns_for_role_level(
        self,
        role_slug: str,
        level_slug: str,
        min_samples: int = 3
    ) -> Optional[dict]:
        """Learn interview pattern from multiple transcripts"""
        async with self.pool.acquire() as conn:
            # Get all flows for this role+level
            flows = await conn.fetch("""
                SELECT f.*
                FROM interview_flows f
                JOIN interview_transcripts t ON f.transcript_id = t.id
                JOIN job_roles jr ON t.job_role_id = jr.id
                JOIN levels l ON t.level_id = l.id
                WHERE jr.slug = $1 AND l.slug = $2
                  AND f.extraction_confidence > 0.5
            """, role_slug, level_slug)

            if len(flows) < min_samples:
                return None

            # Average the patterns
            avg_warmup = sum(f['warmup_pct'] for f in flows) // len(flows)
            avg_core = sum(f['core_pct'] for f in flows) // len(flows)
            avg_depth = sum(f['depth_pct'] for f in flows) // len(flows)
            avg_wrapup = 100 - avg_warmup - avg_core - avg_depth

            avg_questions = sum(f['total_questions'] for f in flows) // len(flows)
            avg_duration = sum(f['avg_question_duration_seconds'] for f in flows) // len(flows)

            # Most common style
            styles = [f['interviewer_style'] for f in flows]
            common_style = max(set(styles), key=styles.count)

            # Get common transitions
            transitions = await conn.fetch("""
                SELECT phrase, occurrence_count
                FROM interviewer_phrases
                WHERE phrase_type = 'transition'
                ORDER BY occurrence_count DESC
                LIMIT 5
            """)

            followups = await conn.fetch("""
                SELECT phrase, occurrence_count
                FROM interviewer_phrases
                WHERE phrase_type = 'followup'
                ORDER BY occurrence_count DESC
                LIMIT 5
            """)

            return {
                'sections': [
                    {'name': 'warmup', 'duration_pct': avg_warmup, 'typical_questions': max(1, avg_questions // 10)},
                    {'name': 'core', 'duration_pct': avg_core, 'typical_questions': avg_questions // 2},
                    {'name': 'depth', 'duration_pct': avg_depth, 'typical_questions': avg_questions // 4},
                    {'name': 'wrapup', 'duration_pct': avg_wrapup, 'typical_questions': 1}
                ],
                'transitions': [t['phrase'] for t in transitions],
                'followup_triggers': [f['phrase'] for f in followups],
                'pacing': {
                    'questions_per_10min': (avg_questions * 10) // (sum(f['duration_minutes'] for f in flows) // len(flows)),
                    'avg_question_duration_seconds': avg_duration
                },
                'interviewer_style': common_style,
                'sample_count': len(flows),
                'confidence': sum(f['extraction_confidence'] for f in flows) / len(flows)
            }


# Test
if __name__ == "__main__":
    async def test():
        inserter = TranscriptDatabaseInserter()
        await inserter.connect()

        # Seed curated patterns
        stats = await inserter.seed_curated_patterns()
        print(f"\nSeeded: {stats}")

        # Get stats
        db_stats = await inserter.get_stats()
        print(f"\nDatabase stats:")
        print(f"  Transcripts: {db_stats['transcripts']}")
        print(f"  Patterns: {db_stats['patterns']}")
        print(f"  Phrases: {db_stats['phrases']}")

        await inserter.close()

    asyncio.run(test())
