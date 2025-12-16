"""
Tactiq Transcript Loader
Parses tactiq.io YouTube transcript files and loads them into the database
"""

import os
import re
import json
import asyncio
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


@dataclass
class TactiqTranscript:
    """Parsed tactiq transcript"""
    video_id: str
    title: str
    url: str
    full_text: str
    duration_seconds: int
    segments: list = field(default_factory=list)  # List of (timestamp, text)

    # Extracted content
    key_tips: list = field(default_factory=list)
    example_answers: list = field(default_factory=list)
    questions_covered: list = field(default_factory=list)


@dataclass
class InterviewTip:
    """Extracted interview tip/advice"""
    content: str
    category: str  # technique, framework, preparation, etc.
    context: str  # Where in the transcript it came from
    source_video_id: str


class TactiqParser:
    """Parses tactiq transcript files"""

    # Patterns to identify key advice sections
    TIP_INDICATORS = [
        r'(?:tip|key|important|remember|always|never|make sure|the (?:best|most important)|here\'s (?:what|how))',
        r'(?:step (?:one|two|three|four|five|\d+))',
        r'(?:first|second|third|finally)',
        r'(?:do\'?s? and don\'?ts?)',
    ]

    # Patterns to identify example answers
    EXAMPLE_INDICATORS = [
        r'(?:here\'s (?:a|an) (?:great|good|brilliant) answer)',
        r'(?:for example)',
        r'(?:a typical response)',
        r'(?:(?:my|the) answer (?:is|would be))',
        r'(?:you (?:could|should|might) say)',
    ]

    # Common interview questions
    QUESTION_PATTERNS = [
        r'tell (?:me|us) about yourself',
        r'why do you want (?:this job|to work here)',
        r'what are your (?:strengths|weaknesses)',
        r'where do you see yourself',
        r'why should we hire you',
        r'tell (?:me|us) about a time',
        r'describe a (?:situation|time) when',
        r'how do you (?:handle|deal with)',
        r'what is your (?:greatest|biggest)',
    ]

    def parse_file(self, filepath: Path) -> Optional[TactiqTranscript]:
        """Parse a tactiq transcript file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            lines = content.strip().split('\n')

            # Parse header
            title = "No title found"
            url = ""
            video_id = ""

            for line in lines[:5]:
                # Check for YouTube URL first (more specific)
                if 'youtube.com/watch' in line:
                    url = line.replace('# ', '').strip()
                    # Extract video ID from URL like youtube.com/watch/ABC123 or watch?v=ABC123
                    match = re.search(r'watch/([a-zA-Z0-9_-]+)', url)
                    if match:
                        video_id = match.group(1)
                    else:
                        # Try watch?v= format
                        match = re.search(r'watch\?v=([a-zA-Z0-9_-]+)', url)
                        if match:
                            video_id = match.group(1)
                # Check for title (skip tactiq header and URL lines)
                elif line.startswith('# ') and 'tactiq.io' not in line.lower() and 'youtube.com' not in line.lower():
                    title = line[2:].strip()

            # Parse timestamped segments
            segments = []
            full_text_parts = []
            last_timestamp = 0

            for line in lines:
                # Match timestamp pattern: HH:MM:SS.mmm or MM:SS.mmm
                match = re.match(r'^(\d{1,2}):(\d{2}):(\d{2})\.(\d{3})\s+(.*)$', line)
                if match:
                    hours = int(match.group(1))
                    minutes = int(match.group(2))
                    seconds = int(match.group(3))
                    text = match.group(5).strip()

                    if text and text != "No text":
                        timestamp = hours * 3600 + minutes * 60 + seconds
                        segments.append((timestamp, text))
                        full_text_parts.append(text)
                        last_timestamp = max(last_timestamp, timestamp)

            if not segments:
                return None

            full_text = ' '.join(full_text_parts)

            transcript = TactiqTranscript(
                video_id=video_id,
                title=title,
                url=url,
                full_text=full_text,
                duration_seconds=last_timestamp,
                segments=segments
            )

            # Extract tips and examples
            self._extract_tips(transcript)
            self._extract_examples(transcript)
            self._extract_questions(transcript)

            return transcript

        except Exception as e:
            print(f"[ERROR] Failed to parse {filepath}: {e}")
            return None

    def _extract_tips(self, transcript: TactiqTranscript):
        """Extract key tips from transcript"""
        full_text_lower = transcript.full_text.lower()

        # Split into sentences (roughly)
        sentences = re.split(r'[.!?]+', transcript.full_text)

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20 or len(sentence) > 500:
                continue

            sentence_lower = sentence.lower()

            # Check if this sentence contains tip indicators
            for pattern in self.TIP_INDICATORS:
                if re.search(pattern, sentence_lower):
                    # Determine category based on content
                    category = self._categorize_tip(sentence_lower)

                    tip = InterviewTip(
                        content=sentence,
                        category=category,
                        context=sentence[:100],
                        source_video_id=transcript.video_id
                    )
                    transcript.key_tips.append(tip)
                    break

    def _extract_examples(self, transcript: TactiqTranscript):
        """Extract example answers from transcript"""
        full_text = transcript.full_text

        # Look for example answer patterns
        for pattern in self.EXAMPLE_INDICATORS:
            matches = list(re.finditer(pattern, full_text, re.IGNORECASE))
            for match in matches:
                # Get context around the match (the example answer)
                start = match.end()
                # Find the end of the example (next sentence or ~300 chars)
                end = min(start + 500, len(full_text))
                example_text = full_text[start:end]

                # Clean up
                example_text = example_text.strip()
                if example_text.startswith(':'):
                    example_text = example_text[1:].strip()

                # Find end of example (period, question mark, or quote)
                end_match = re.search(r'[.!?](?:\s|$)', example_text)
                if end_match:
                    example_text = example_text[:end_match.end()].strip()

                if len(example_text) > 50:
                    transcript.example_answers.append(example_text)

    def _extract_questions(self, transcript: TactiqTranscript):
        """Extract interview questions covered in the transcript"""
        full_text_lower = transcript.full_text.lower()

        for pattern in self.QUESTION_PATTERNS:
            if re.search(pattern, full_text_lower):
                # Format the question nicely
                match = re.search(pattern, full_text_lower)
                if match:
                    question = match.group(0).capitalize()
                    if not question.endswith('?'):
                        question += '?'
                    if question not in transcript.questions_covered:
                        transcript.questions_covered.append(question)

    def _categorize_tip(self, text: str) -> str:
        """Categorize a tip based on its content"""
        if any(word in text for word in ['star', 'situation', 'task', 'action', 'result']):
            return 'framework'
        elif any(word in text for word in ['practice', 'prepare', 'research', 'homework']):
            return 'preparation'
        elif any(word in text for word in ['story', 'example', 'tell', 'show']):
            return 'technique'
        elif any(word in text for word in ['confident', 'nervous', 'calm', 'relax']):
            return 'technique'
        elif any(word in text for word in ['dress', 'arrive', 'virtual', 'camera']):
            return 'preparation'
        elif any(word in text for word in ['future', 'envision', 'imagine']):
            return 'technique'
        else:
            return 'best_practice'


class TactiqDatabaseInserter:
    """Inserts tactiq transcripts into database"""

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None

    async def connect(self):
        """Create connection pool"""
        self.pool = await asyncpg.create_pool(self.database_url)
        print("[DB] Connected for tactiq insertion")

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()

    async def insert_transcript(self, transcript: TactiqTranscript) -> Optional[str]:
        """Insert transcript into interview_transcripts table"""
        async with self.pool.acquire() as conn:
            # Check if already exists
            existing = await conn.fetchval(
                "SELECT id FROM interview_transcripts WHERE source_id = $1",
                transcript.video_id
            )
            if existing:
                print(f"  [SKIP] Transcript {transcript.video_id} already exists")
                return existing

            # Insert transcript (job_role_id and level_id are optional UUIDs)
            # source_type must be: youtube, podcast, mock_platform, curated, synthetic
            transcript_id = await conn.fetchval("""
                INSERT INTO interview_transcripts (
                    source_type, source_id, source_url, source_title,
                    full_transcript, duration_seconds, company_style, quality_score
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING id
            """,
                'youtube',  # Using 'youtube' as these are YouTube transcripts via tactiq
                transcript.video_id or f"tactiq-{hash(transcript.url) % 100000}",
                transcript.url,
                transcript.title,
                transcript.full_text,
                transcript.duration_seconds,
                'general',  # General style applicable to all
                4           # Good quality (1-5 scale)
            )

            return str(transcript_id)

    async def insert_knowledge_article(self, transcript: TactiqTranscript) -> Optional[str]:
        """Insert transcript as a knowledge article"""
        # Create summary from first few sentences
        sentences = re.split(r'[.!?]+', transcript.full_text)
        summary = '. '.join(s.strip() for s in sentences[:3] if s.strip())[:300]
        if len(summary) < len('. '.join(s.strip() for s in sentences[:3] if s.strip())):
            summary += '...'

        # Determine knowledge type based on title
        title_lower = transcript.title.lower()
        if 'tell me about yourself' in title_lower:
            knowledge_type = 'technique'
        elif 'quick answer' in title_lower or 'questions and answers' in title_lower:
            knowledge_type = 'preparation'
        elif 'stand out' in title_lower or 'hbr' in title_lower:
            knowledge_type = 'best_practice'
        elif 'behavioral' in title_lower or 'star' in title_lower:
            knowledge_type = 'framework'
        else:
            knowledge_type = 'technique'

        slug = f"tactiq-{transcript.video_id}"

        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO interview_knowledge (
                        slug, title, knowledge_type, summary, content,
                        key_points, examples, applies_to, source, source_url
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (slug) DO UPDATE SET
                        title = EXCLUDED.title,
                        summary = EXCLUDED.summary,
                        content = EXCLUDED.content,
                        key_points = EXCLUDED.key_points,
                        examples = EXCLUDED.examples,
                        updated_at = NOW()
                """,
                    slug,
                    transcript.title,
                    knowledge_type,
                    summary,
                    transcript.full_text,
                    json.dumps([tip.content for tip in transcript.key_tips[:20]]),
                    json.dumps(transcript.example_answers[:10]),
                    ['candidate', 'behavioral', 'general'],
                    'tactiq-youtube',
                    transcript.url
                )
                return slug
            except Exception as e:
                print(f"  [ERROR] Failed to insert knowledge article: {e}")
                return None

    async def insert_tips_as_criteria(self, transcript: TactiqTranscript):
        """Insert key tips as interview knowledge or scoring guidance"""
        # Group tips by category
        tips_by_category = {}
        for tip in transcript.key_tips:
            if tip.category not in tips_by_category:
                tips_by_category[tip.category] = []
            tips_by_category[tip.category].append(tip.content)

        # We could insert these as additional knowledge or criteria
        # For now, they're captured in the key_points of the knowledge article
        return tips_by_category

    async def get_stats(self) -> dict:
        """Get database statistics"""
        async with self.pool.acquire() as conn:
            tactiq_transcripts = await conn.fetchval(
                "SELECT COUNT(*) FROM interview_transcripts WHERE source_type = 'tactiq'"
            )
            tactiq_knowledge = await conn.fetchval(
                "SELECT COUNT(*) FROM interview_knowledge WHERE source = 'tactiq-youtube'"
            )

        return {
            'tactiq_transcripts': tactiq_transcripts,
            'tactiq_knowledge': tactiq_knowledge
        }


async def load_tactiq_transcripts(transcript_dir: Path = None):
    """Main entry point to load tactiq transcripts"""
    if transcript_dir is None:
        transcript_dir = Path(__file__).parent.parent.parent

    print("\n" + "#" * 60)
    print("#  TACTIQ TRANSCRIPT LOADER")
    print("#" * 60)

    # Find all tactiq transcript files
    tactiq_files = list(transcript_dir.glob("tactiq-free-transcript-*.txt"))

    if not tactiq_files:
        print(f"[ERROR] No tactiq files found in {transcript_dir}")
        return

    print(f"\nFound {len(tactiq_files)} tactiq transcript files:")
    for f in tactiq_files:
        print(f"  - {f.name}")

    # Parse all files
    parser = TactiqParser()
    transcripts = []

    print("\n" + "=" * 60)
    print("PARSING TRANSCRIPTS")
    print("=" * 60)

    for filepath in tactiq_files:
        transcript = parser.parse_file(filepath)
        if transcript:
            transcripts.append(transcript)
            print(f"  [OK] {transcript.title[:50]}...")
            print(f"       Video ID: {transcript.video_id}")
            print(f"       Duration: {transcript.duration_seconds // 60}:{transcript.duration_seconds % 60:02d}")
            print(f"       Tips extracted: {len(transcript.key_tips)}")
            print(f"       Examples found: {len(transcript.example_answers)}")
            print(f"       Questions covered: {len(transcript.questions_covered)}")
        else:
            print(f"  [FAIL] Could not parse {filepath.name}")

    if not transcripts:
        print("[ERROR] No transcripts parsed successfully")
        return

    # Insert into database
    inserter = TactiqDatabaseInserter()
    await inserter.connect()

    print("\n" + "=" * 60)
    print("INSERTING INTO DATABASE")
    print("=" * 60)

    for transcript in transcripts:
        # Insert as transcript
        transcript_id = await inserter.insert_transcript(transcript)
        if transcript_id:
            print(f"  [OK] Transcript: {transcript.title[:40]}... -> {transcript_id[:8]}...")

        # Insert as knowledge article
        slug = await inserter.insert_knowledge_article(transcript)
        if slug:
            print(f"  [OK] Knowledge: {slug}")

    # Get final stats
    stats = await inserter.get_stats()

    print("\n" + "=" * 60)
    print("DATABASE TOTALS")
    print("=" * 60)
    print(f"  Tactiq transcripts: {stats['tactiq_transcripts']}")
    print(f"  Tactiq knowledge articles: {stats['tactiq_knowledge']}")

    # Show sample of extracted content
    print("\n" + "=" * 60)
    print("SAMPLE EXTRACTED CONTENT")
    print("=" * 60)

    for transcript in transcripts[:2]:
        print(f"\n--- {transcript.title} ---")
        print(f"Questions covered: {transcript.questions_covered[:5]}")
        if transcript.key_tips:
            print(f"Sample tip: {transcript.key_tips[0].content[:150]}...")
        if transcript.example_answers:
            print(f"Sample example: {transcript.example_answers[0][:150]}...")

    await inserter.close()

    return stats


if __name__ == "__main__":
    asyncio.run(load_tactiq_transcripts())
