"""
Interview Content Collection Agent
Collects interview questions and mock interview transcripts from multiple sources
"""

from .agent import InterviewCollectionAgent
from .db_inserter import DatabaseInserter, UnifiedQuestion
from .interview_transcript_collector import (
    InterviewTranscriptParser,
    InterviewFlowAnalyzer,
    YouTubeInterviewCollector,
    CuratedInterviewTemplates,
    InterviewTranscript,
    TranscriptSegment,
    InterviewFlow
)
from .transcript_db_inserter import TranscriptDatabaseInserter, InterviewPatternLearner

__all__ = [
    # Main agent
    'InterviewCollectionAgent',

    # Question handling
    'DatabaseInserter',
    'UnifiedQuestion',

    # Transcript handling
    'InterviewTranscriptParser',
    'InterviewFlowAnalyzer',
    'YouTubeInterviewCollector',
    'CuratedInterviewTemplates',
    'InterviewTranscript',
    'TranscriptSegment',
    'InterviewFlow',
    'TranscriptDatabaseInserter',
    'InterviewPatternLearner',
]
