"""
Interview Question Collection Agent
Main orchestrator that collects questions from all sources and populates the database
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
load_dotenv()

# Import all collectors
from .kaggle_loader import KaggleDatasetLoader, KaggleQuestion
from .huggingface_loader import HuggingFaceLoader, HFQuestion
from .github_scraper import GitHubInterviewScraper, GitHubQuestion
from .company_questions import CompanyQuestionsLoader, CompanyQuestion
from .competency_questions import CompetencyQuestionsLoader, CompetencyQuestion
from .industry_questions import IndustryQuestionsLoader, IndustryQuestion
from .youtube_scraper import YouTubeInterviewScraper, ExtractedQuestion
from .db_inserter import DatabaseInserter, UnifiedQuestion
from .interview_transcript_collector import (
    YouTubeInterviewCollector,
    CuratedInterviewTemplates,
    InterviewTranscriptParser,
    InterviewFlowAnalyzer,
    InterviewTranscript
)
from .transcript_db_inserter import TranscriptDatabaseInserter


class InterviewCollectionAgent:
    """
    Main collection agent that orchestrates gathering interview questions
    from multiple sources and inserting them into the database.
    """

    def __init__(self):
        # Initialize question collectors
        self.kaggle_loader = KaggleDatasetLoader()
        self.hf_loader = HuggingFaceLoader()
        self.github_scraper = GitHubInterviewScraper()
        self.company_loader = CompanyQuestionsLoader()
        self.competency_loader = CompetencyQuestionsLoader()
        self.industry_loader = IndustryQuestionsLoader()
        self.youtube_scraper = YouTubeInterviewScraper()

        # Initialize transcript collectors
        self.youtube_interview_collector = YouTubeInterviewCollector()
        self.curated_templates = CuratedInterviewTemplates()

        # Database inserters
        self.db_inserter = DatabaseInserter()
        self.transcript_db_inserter = TranscriptDatabaseInserter()

        # Stats
        self.stats = {
            'start_time': None,
            'end_time': None,
            'sources': {},
            'transcripts': {}
        }

    def _convert_to_unified(self, question, source_type: str) -> UnifiedQuestion:
        """Convert any question type to UnifiedQuestion format"""

        if isinstance(question, KaggleQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=question.answer_text,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"kaggle:{question.source_dataset}"
            )

        elif isinstance(question, HFQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=question.answer_text,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"huggingface:{question.source_dataset}",
                technology=question.technology
            )

        elif isinstance(question, GitHubQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=question.answer_text,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"github:{question.source_repo}",
                technology=question.technology
            )

        elif isinstance(question, CompanyQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=question.answer_guidance,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"company:{question.source}",
                company=question.company,
                tags=[question.principle] if question.principle else None
            )

        elif isinstance(question, CompetencyQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=None,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"competency:{question.source}",
                competency=question.competency
            )

        elif isinstance(question, IndustryQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=None,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"industry:{question.industry}",
                follow_ups=question.follow_ups,
                tags=question.ideal_answer_elements[:5] if question.ideal_answer_elements else None
            )

        elif isinstance(question, ExtractedQuestion):
            return UnifiedQuestion(
                question_text=question.question_text,
                answer_text=question.answer_text,
                category=question.category,
                job_role=question.job_role,
                difficulty=question.difficulty,
                source=f"youtube:{question.source_video_id}"
            )

        else:
            raise ValueError(f"Unknown question type: {type(question)}")

    async def collect_from_kaggle(self) -> list[UnifiedQuestion]:
        """Collect questions from Kaggle datasets"""
        print("\n" + "=" * 60)
        print("COLLECTING FROM KAGGLE")
        print("=" * 60)

        questions = await self.kaggle_loader.load_all()
        unified = [self._convert_to_unified(q, "kaggle") for q in questions]

        self.stats['sources']['kaggle'] = len(unified)
        return unified

    async def collect_from_huggingface(self) -> list[UnifiedQuestion]:
        """Collect questions from HuggingFace datasets"""
        print("\n" + "=" * 60)
        print("COLLECTING FROM HUGGINGFACE")
        print("=" * 60)

        questions = await self.hf_loader.load_all()
        unified = [self._convert_to_unified(q, "huggingface") for q in questions]

        self.stats['sources']['huggingface'] = len(unified)
        return unified

    async def collect_from_github(self) -> list[UnifiedQuestion]:
        """Collect questions from GitHub repositories"""
        print("\n" + "=" * 60)
        print("COLLECTING FROM GITHUB")
        print("=" * 60)

        questions = await self.github_scraper.load_all()
        unified = [self._convert_to_unified(q, "github") for q in questions]

        self.stats['sources']['github'] = len(unified)
        return unified

    def collect_company_questions(self) -> list[UnifiedQuestion]:
        """Collect company-specific questions"""
        print("\n" + "=" * 60)
        print("COLLECTING COMPANY QUESTIONS")
        print("=" * 60)

        questions = self.company_loader.load_all()
        unified = [self._convert_to_unified(q, "company") for q in questions]

        self.stats['sources']['company'] = len(unified)
        print(f"[OK] Loaded {len(unified)} company questions")
        return unified

    def collect_competency_questions(self) -> list[UnifiedQuestion]:
        """Collect competency-based questions"""
        print("\n" + "=" * 60)
        print("COLLECTING COMPETENCY QUESTIONS")
        print("=" * 60)

        questions = self.competency_loader.load_all()
        unified = [self._convert_to_unified(q, "competency") for q in questions]

        self.stats['sources']['competency'] = len(unified)
        print(f"[OK] Loaded {len(unified)} competency questions")
        return unified

    def collect_industry_questions(self) -> list[UnifiedQuestion]:
        """Collect industry-specific questions with rich metadata"""
        print("\n" + "=" * 60)
        print("COLLECTING INDUSTRY-SPECIFIC QUESTIONS")
        print("=" * 60)

        questions = self.industry_loader.load_all()
        unified = [self._convert_to_unified(q, "industry") for q in questions]

        self.stats['sources']['industry'] = len(unified)
        print(f"[OK] Loaded {len(unified)} industry questions")
        return unified

    async def collect_from_youtube(self, max_videos: int = 5) -> list[UnifiedQuestion]:
        """Collect questions from YouTube transcripts (optional - requires more setup)"""
        print("\n" + "=" * 60)
        print("COLLECTING FROM YOUTUBE (Limited)")
        print("=" * 60)

        try:
            # Only collect from a few videos to avoid rate limits
            questions = await self.youtube_scraper.collect_from_search(
                "job interview questions and answers",
                max_videos=max_videos
            )
            unified = [self._convert_to_unified(q, "youtube") for q in questions]
            self.stats['sources']['youtube'] = len(unified)
            return unified
        except Exception as e:
            print(f"[WARN] YouTube collection skipped: {e}")
            self.stats['sources']['youtube'] = 0
            return []

    async def collect_interview_transcripts(self, searches: list[str] = None, max_per_search: int = 3) -> list[InterviewTranscript]:
        """Collect mock interview transcripts from YouTube"""
        print("\n" + "=" * 60)
        print("COLLECTING INTERVIEW TRANSCRIPTS")
        print("=" * 60)

        if searches is None:
            searches = [
                "mock software engineer interview",
                "mock behavioral interview",
                "mock product manager interview",
                "mock technical interview google",
                "senior engineer interview",
            ]

        all_transcripts = []

        for search_query in searches:
            print(f"\n  Searching: {search_query}")
            try:
                transcripts = await self.youtube_interview_collector.collect_from_search(
                    search_query,
                    max_videos=max_per_search
                )
                all_transcripts.extend(transcripts)
                print(f"    [OK] Collected {len(transcripts)} transcripts")
            except Exception as e:
                print(f"    [WARN] Failed: {e}")

        self.stats['transcripts']['youtube'] = len(all_transcripts)
        return all_transcripts

    def collect_curated_transcripts(self) -> list[InterviewTranscript]:
        """Collect curated interview templates as sample transcripts"""
        print("\n" + "=" * 60)
        print("COLLECTING CURATED INTERVIEW TEMPLATES")
        print("=" * 60)

        transcripts = []

        for (role_slug, level_slug) in self.curated_templates.TEMPLATES.keys():
            transcript = self.curated_templates.get_sample_transcript(role_slug, level_slug)
            if transcript:
                transcripts.append(transcript)
                print(f"  [OK] {role_slug} {level_slug}")

        self.stats['transcripts']['curated'] = len(transcripts)
        return transcripts

    async def run_transcript_collection(self, include_youtube: bool = False) -> dict:
        """Run transcript collection pipeline separately"""
        print("\n" + "#" * 60)
        print("#  INTERVIEW TRANSCRIPT COLLECTION")
        print("#  Learning interview structure patterns...")
        print("#" * 60)

        # Connect to transcript database
        await self.transcript_db_inserter.connect()

        all_transcripts = []

        # Always collect curated templates
        all_transcripts.extend(self.collect_curated_transcripts())

        # Optionally collect from YouTube
        if include_youtube:
            all_transcripts.extend(await self.collect_interview_transcripts())

        # Insert into database
        print("\n" + "=" * 60)
        print("INSERTING TRANSCRIPTS INTO DATABASE")
        print("=" * 60)

        insert_stats = await self.transcript_db_inserter.insert_batch_transcripts(all_transcripts)
        print(f"  Inserted: {insert_stats['inserted']}")
        print(f"  Skipped: {insert_stats['skipped']}")
        print(f"  Errors: {insert_stats['errors']}")

        # Seed curated patterns
        print("\n" + "=" * 60)
        print("SEEDING INTERVIEW PATTERNS")
        print("=" * 60)

        pattern_stats = await self.transcript_db_inserter.seed_curated_patterns()
        print(f"  Patterns: {pattern_stats['patterns']}")
        print(f"  Phrases: {pattern_stats['phrases']}")

        # Get stats
        db_stats = await self.transcript_db_inserter.get_stats()

        await self.transcript_db_inserter.close()

        return {
            'collected': self.stats['transcripts'],
            'insert_stats': insert_stats,
            'pattern_stats': pattern_stats,
            'db_stats': db_stats
        }

    async def run_full_collection(self, include_youtube: bool = False, include_transcripts: bool = True) -> dict:
        """Run the full collection pipeline including questions and transcripts"""
        self.stats['start_time'] = datetime.now()
        all_questions = []

        print("\n" + "#" * 60)
        print("#  INTERVIEW QUESTION COLLECTION AGENT")
        print("#  Starting full collection...")
        print("#" * 60)

        # Connect to database
        await self.db_inserter.connect()

        # Collect from all sources
        all_questions.extend(await self.collect_from_kaggle())
        all_questions.extend(await self.collect_from_huggingface())
        all_questions.extend(await self.collect_from_github())
        all_questions.extend(self.collect_company_questions())
        all_questions.extend(self.collect_competency_questions())
        all_questions.extend(self.collect_industry_questions())

        if include_youtube:
            all_questions.extend(await self.collect_from_youtube())

        # Insert into database
        print("\n" + "=" * 60)
        print("INSERTING QUESTIONS INTO DATABASE")
        print("=" * 60)

        insert_stats = await self.db_inserter.insert_batch(all_questions)

        # Get final database stats
        db_stats = await self.db_inserter.get_stats()

        # Close database connection
        await self.db_inserter.close()

        self.stats['insert_stats'] = insert_stats
        self.stats['db_stats'] = db_stats

        # Collect interview transcripts for structure learning
        if include_transcripts:
            transcript_stats = await self.run_transcript_collection(include_youtube=include_youtube)
            self.stats['transcript_stats'] = transcript_stats

        self.stats['end_time'] = datetime.now()

        # Print summary
        self._print_summary()

        return self.stats

    def _print_summary(self):
        """Print collection summary"""
        print("\n" + "#" * 60)
        print("#  COLLECTION COMPLETE")
        print("#" * 60)

        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        print(f"\nDuration: {duration:.1f} seconds")

        print("\n--- Questions Collected by Source ---")
        for source, count in self.stats['sources'].items():
            print(f"  {source}: {count}")
        print(f"  TOTAL COLLECTED: {sum(self.stats['sources'].values())}")

        print("\n--- Question Database Insertion ---")
        insert = self.stats['insert_stats']
        print(f"  New questions inserted: {insert['inserted']}")
        print(f"  Duplicates skipped: {insert['duplicates']}")
        print(f"  Errors: {insert['errors']}")

        print("\n--- Question Database Totals ---")
        db = self.stats['db_stats']
        print(f"  Total questions: {db['total']}")
        print("\n  By category:")
        for cat, count in db['by_category'].items():
            print(f"    {cat}: {count}")
        print("\n  By difficulty:")
        for diff, count in db['by_difficulty'].items():
            print(f"    Level {diff}: {count}")

        # Transcript stats if collected
        if 'transcript_stats' in self.stats:
            print("\n--- Interview Transcripts ---")
            ts = self.stats['transcript_stats']
            if 'collected' in ts:
                for source, count in ts['collected'].items():
                    print(f"  {source}: {count}")
            if 'db_stats' in ts:
                print(f"\n  Total transcripts: {ts['db_stats'].get('transcripts', 0)}")
                print(f"  Interview patterns: {ts['db_stats'].get('patterns', 0)}")
                print(f"  Interviewer phrases: {ts['db_stats'].get('phrases', 0)}")


async def main():
    """Main entry point"""
    agent = InterviewCollectionAgent()

    # Run full collection with questions and interview structure patterns
    # - include_youtube=True: Also collect from YouTube (slower, may hit rate limits)
    # - include_transcripts=True: Collect mock interview transcripts for structure learning
    stats = await agent.run_full_collection(
        include_youtube=False,
        include_transcripts=True
    )

    return stats


async def collect_transcripts_only():
    """Collect only interview transcripts (useful for structure learning)"""
    agent = InterviewCollectionAgent()
    stats = await agent.run_transcript_collection(include_youtube=False)
    return stats


if __name__ == "__main__":
    asyncio.run(main())
