"""
Interview Transcript Collector
Collects and processes mock interview transcripts to learn interview structure patterns
"""

import re
import json
import asyncio
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

from youtube_transcript_api import YouTubeTranscriptApi
import httpx


@dataclass
class TranscriptSegment:
    """A single segment from an interview transcript"""
    segment_order: int
    speaker: str  # 'interviewer', 'candidate', 'unknown'
    content: str
    section: str = 'unknown'  # warmup, core, depth, wrapup
    is_question: bool = False
    question_type: Optional[str] = None
    start_time_seconds: Optional[int] = None
    end_time_seconds: Optional[int] = None
    duration_seconds: Optional[int] = None


@dataclass
class InterviewFlow:
    """Extracted interview structure/flow"""
    total_questions: int
    duration_minutes: int
    interviewer_style: str
    warmup_pct: int
    core_pct: int
    depth_pct: int
    wrapup_pct: int
    behavioral_count: int
    technical_count: int
    situational_count: int
    general_count: int
    avg_question_duration_seconds: int
    followup_frequency: float
    transition_style: str
    extraction_confidence: float


@dataclass
class InterviewTranscript:
    """Complete interview transcript with metadata"""
    source_type: str
    source_id: str
    source_url: str
    source_title: str
    full_transcript: str
    duration_seconds: Optional[int] = None
    job_role: Optional[str] = None
    level: Optional[str] = None
    company_style: Optional[str] = None
    industry: Optional[str] = None
    segments: list[TranscriptSegment] = field(default_factory=list)
    flow: Optional[InterviewFlow] = None
    quality_score: Optional[int] = None
    published_at: Optional[datetime] = None


class InterviewTranscriptParser:
    """Parses raw transcripts to extract structure and segments"""

    # Question indicators
    QUESTION_PATTERNS = [
        r'\?$',  # Ends with question mark
        r'^(tell me|describe|explain|what|how|why|when|where|who|can you|could you|would you)',
        r'^(walk me through|give me an example|share a time)',
    ]

    # Section transition phrases
    TRANSITION_PHRASES = {
        'warmup': [
            'tell me about yourself', 'walk me through your background',
            'how are you', 'thanks for joining', 'before we begin',
            'let me introduce', 'welcome to', 'nice to meet'
        ],
        'core': [
            'let\'s dive into', 'moving on to', 'now i\'d like to',
            'tell me about a time', 'describe a situation',
            'let\'s talk about', 'i want to understand'
        ],
        'depth': [
            'let\'s go deeper', 'can you elaborate', 'tell me more',
            'what was the outcome', 'how did that turn out',
            'what would you do differently', 'dig into'
        ],
        'wrapup': [
            'any questions for me', 'before we wrap up',
            'in closing', 'last question', 'to finish',
            'thank you for your time', 'we\'re out of time'
        ]
    }

    # Question type indicators
    QUESTION_TYPE_INDICATORS = {
        'behavioral': [
            'tell me about a time', 'describe a situation', 'give an example',
            'share an experience', 'walk me through a time', 'have you ever',
            'what did you do when', 'how did you handle'
        ],
        'technical': [
            'how would you implement', 'explain how', 'what is',
            'describe the difference', 'write a function', 'design a system',
            'what algorithm', 'how does', 'technical', 'code'
        ],
        'situational': [
            'what would you do if', 'how would you handle',
            'imagine a scenario', 'suppose that', 'hypothetically',
            'if you were', 'what approach would you take'
        ],
        'general': [
            'tell me about yourself', 'why this company', 'why this role',
            'where do you see yourself', 'what are your strengths',
            'what motivates you', 'career goals'
        ]
    }

    # Followup indicators
    FOLLOWUP_INDICATORS = [
        'can you elaborate', 'tell me more', 'why did you',
        'what happened next', 'and then', 'specifically',
        'what was the result', 'how did that go'
    ]

    def __init__(self):
        self.compiled_patterns = [re.compile(p, re.IGNORECASE) for p in self.QUESTION_PATTERNS]

    def parse_transcript(self, raw_text: str, timed_segments: list[dict] = None) -> list[TranscriptSegment]:
        """Parse raw transcript text into structured segments"""
        segments = []

        if timed_segments:
            # Use timed segments from YouTube API
            segments = self._parse_timed_segments(timed_segments)
        else:
            # Parse plain text
            segments = self._parse_plain_text(raw_text)

        # Identify speakers and questions
        segments = self._identify_speakers(segments)
        segments = self._identify_questions(segments)
        segments = self._identify_sections(segments)

        return segments

    def _parse_timed_segments(self, timed_segments: list[dict]) -> list[TranscriptSegment]:
        """Parse YouTube-style timed segments"""
        result = []
        for i, seg in enumerate(timed_segments):
            result.append(TranscriptSegment(
                segment_order=i,
                speaker='unknown',
                content=seg.get('text', '').strip(),
                start_time_seconds=int(seg.get('start', 0)),
                duration_seconds=int(seg.get('duration', 0))
            ))
        return result

    def _parse_plain_text(self, text: str) -> list[TranscriptSegment]:
        """Parse plain text transcript into segments"""
        # Split by speaker labels or double newlines
        speaker_pattern = re.compile(r'^(interviewer|candidate|host|guest|q|a)\s*[:\-]', re.IGNORECASE | re.MULTILINE)

        segments = []
        parts = speaker_pattern.split(text)

        # Reassemble with speaker labels
        i = 0
        seg_order = 0
        while i < len(parts):
            content = parts[i].strip()
            if content:
                segments.append(TranscriptSegment(
                    segment_order=seg_order,
                    speaker='unknown',
                    content=content
                ))
                seg_order += 1
            i += 1

        # If no speaker labels found, split by paragraphs
        if len(segments) <= 1:
            paragraphs = text.split('\n\n')
            segments = []
            for i, para in enumerate(paragraphs):
                content = para.strip()
                if content and len(content) > 10:
                    segments.append(TranscriptSegment(
                        segment_order=i,
                        speaker='unknown',
                        content=content
                    ))

        return segments

    def _identify_speakers(self, segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
        """Identify interviewer vs candidate based on content patterns"""
        for i, seg in enumerate(segments):
            content_lower = seg.content.lower()

            # Check for explicit labels
            if any(label in content_lower[:20] for label in ['interviewer:', 'host:', 'q:']):
                seg.speaker = 'interviewer'
            elif any(label in content_lower[:20] for label in ['candidate:', 'guest:', 'a:']):
                seg.speaker = 'candidate'
            # Questions are typically from interviewer
            elif self._is_question(seg.content):
                seg.speaker = 'interviewer'
            # Long answers are typically from candidate
            elif len(seg.content) > 200:
                seg.speaker = 'candidate'
            # Alternating pattern assumption
            elif i > 0 and segments[i-1].speaker == 'interviewer':
                seg.speaker = 'candidate'
            elif i > 0 and segments[i-1].speaker == 'candidate':
                seg.speaker = 'interviewer'

        return segments

    def _identify_questions(self, segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
        """Identify which segments are questions and their types"""
        for seg in segments:
            if seg.speaker == 'interviewer':
                seg.is_question = self._is_question(seg.content)
                if seg.is_question:
                    seg.question_type = self._classify_question(seg.content)

        return segments

    def _is_question(self, text: str) -> bool:
        """Check if text is a question"""
        text_clean = text.strip()

        # Check patterns
        for pattern in self.compiled_patterns:
            if pattern.search(text_clean):
                return True

        # Check for question indicators
        text_lower = text_clean.lower()
        for indicators in self.QUESTION_TYPE_INDICATORS.values():
            for indicator in indicators:
                if indicator in text_lower:
                    return True

        return False

    def _classify_question(self, text: str) -> str:
        """Classify question type"""
        text_lower = text.lower()

        # Check for followup first
        for indicator in self.FOLLOWUP_INDICATORS:
            if indicator in text_lower:
                return 'followup'

        # Check each type
        scores = {'behavioral': 0, 'technical': 0, 'situational': 0, 'general': 0}

        for qtype, indicators in self.QUESTION_TYPE_INDICATORS.items():
            for indicator in indicators:
                if indicator in text_lower:
                    scores[qtype] += 1

        # Return highest scoring type
        max_type = max(scores, key=scores.get)
        return max_type if scores[max_type] > 0 else 'general'

    def _identify_sections(self, segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
        """Identify which section each segment belongs to"""
        total = len(segments)
        if total == 0:
            return segments

        current_section = 'warmup'

        for i, seg in enumerate(segments):
            progress = i / total
            content_lower = seg.content.lower()

            # Check for explicit transitions
            for section, phrases in self.TRANSITION_PHRASES.items():
                if any(phrase in content_lower for phrase in phrases):
                    current_section = section
                    break
            else:
                # Infer from position if no explicit transition
                if progress < 0.15:
                    current_section = 'warmup'
                elif progress < 0.75:
                    current_section = 'core'
                elif progress < 0.90:
                    current_section = 'depth'
                else:
                    current_section = 'wrapup'

            seg.section = current_section

        return segments


class InterviewFlowAnalyzer:
    """Analyzes parsed segments to extract interview flow patterns"""

    def analyze(self, segments: list[TranscriptSegment], duration_seconds: int = None) -> InterviewFlow:
        """Analyze segments to extract interview flow"""
        questions = [s for s in segments if s.is_question]
        total_questions = len(questions)

        # Calculate duration
        if duration_seconds:
            duration_minutes = duration_seconds // 60
        elif segments and segments[-1].start_time_seconds:
            duration_minutes = (segments[-1].start_time_seconds + (segments[-1].duration_seconds or 0)) // 60
        else:
            # Estimate: ~2 min per segment
            duration_minutes = len(segments) * 2

        # Count by type
        type_counts = {'behavioral': 0, 'technical': 0, 'situational': 0, 'general': 0}
        for q in questions:
            if q.question_type in type_counts:
                type_counts[q.question_type] += 1
            elif q.question_type == 'followup':
                # Count followups towards the previous question's type
                pass

        # Section distribution
        section_counts = {'warmup': 0, 'core': 0, 'depth': 0, 'wrapup': 0}
        for seg in segments:
            if seg.section in section_counts:
                section_counts[seg.section] += 1

        total_segs = sum(section_counts.values()) or 1
        warmup_pct = int((section_counts['warmup'] / total_segs) * 100)
        core_pct = int((section_counts['core'] / total_segs) * 100)
        depth_pct = int((section_counts['depth'] / total_segs) * 100)
        wrapup_pct = int((section_counts['wrapup'] / total_segs) * 100)

        # Normalize to 100%
        total_pct = warmup_pct + core_pct + depth_pct + wrapup_pct
        if total_pct > 0 and total_pct != 100:
            factor = 100 / total_pct
            warmup_pct = int(warmup_pct * factor)
            core_pct = int(core_pct * factor)
            depth_pct = int(depth_pct * factor)
            wrapup_pct = 100 - warmup_pct - core_pct - depth_pct

        # Calculate avg question duration
        if total_questions > 0 and duration_minutes > 0:
            avg_question_duration = (duration_minutes * 60) // total_questions
        else:
            avg_question_duration = 120  # Default 2 min

        # Followup frequency
        followup_count = len([q for q in questions if q.question_type == 'followup'])
        main_questions = total_questions - followup_count
        followup_frequency = followup_count / main_questions if main_questions > 0 else 0

        # Determine interviewer style
        style = self._determine_style(type_counts, followup_frequency)

        # Determine transition style
        transition_style = self._determine_transition_style(segments)

        # Calculate confidence
        confidence = self._calculate_confidence(segments, questions)

        return InterviewFlow(
            total_questions=total_questions,
            duration_minutes=duration_minutes,
            interviewer_style=style,
            warmup_pct=warmup_pct,
            core_pct=core_pct,
            depth_pct=depth_pct,
            wrapup_pct=wrapup_pct,
            behavioral_count=type_counts['behavioral'],
            technical_count=type_counts['technical'],
            situational_count=type_counts['situational'],
            general_count=type_counts['general'],
            avg_question_duration_seconds=avg_question_duration,
            followup_frequency=round(followup_frequency, 2),
            transition_style=transition_style,
            extraction_confidence=round(confidence, 2)
        )

    def _determine_style(self, type_counts: dict, followup_freq: float) -> str:
        """Determine interviewer style from question distribution"""
        total = sum(type_counts.values()) or 1

        behavioral_pct = type_counts['behavioral'] / total
        technical_pct = type_counts['technical'] / total

        if technical_pct > 0.5:
            return 'technical_heavy'
        elif behavioral_pct > 0.4:
            return 'behavioral_heavy'
        elif followup_freq > 0.5:
            return 'conversational'
        else:
            return 'structured'

    def _determine_transition_style(self, segments: list[TranscriptSegment]) -> str:
        """Analyze transition patterns"""
        transition_words = ['so', 'now', 'moving on', 'next', 'let\'s']
        contextual_words = ['related to that', 'speaking of', 'on that note', 'building on']

        transition_count = 0
        contextual_count = 0

        for seg in segments:
            content_lower = seg.content.lower()[:50]
            if any(word in content_lower for word in transition_words):
                transition_count += 1
            if any(word in content_lower for word in contextual_words):
                contextual_count += 1

        if contextual_count > transition_count:
            return 'contextual'
        elif transition_count > len(segments) * 0.2:
            return 'smooth'
        else:
            return 'abrupt'

    def _calculate_confidence(self, segments: list[TranscriptSegment], questions: list[TranscriptSegment]) -> float:
        """Calculate confidence in extraction quality"""
        confidence = 0.5  # Base

        # More segments = better
        if len(segments) > 20:
            confidence += 0.1
        if len(segments) > 50:
            confidence += 0.1

        # Questions found = better
        if len(questions) > 5:
            confidence += 0.1
        if len(questions) > 10:
            confidence += 0.1

        # Speaker identification
        identified = len([s for s in segments if s.speaker != 'unknown'])
        if identified / len(segments) > 0.8:
            confidence += 0.1

        return min(confidence, 1.0)


class YouTubeInterviewCollector:
    """Collects interview transcripts from YouTube"""

    # Interview-focused channels and search queries
    INTERVIEW_SEARCHES = [
        # Mock interviews
        "mock software engineer interview",
        "mock product manager interview",
        "mock behavioral interview",
        "mock technical interview",
        "mock case interview",
        "mock sales interview",

        # Interview examples by level
        "junior developer interview",
        "senior engineer interview",
        "staff engineer interview",
        "engineering manager interview",

        # Company-specific
        "FAANG interview",
        "Google interview",
        "Amazon interview behavioral",
        "Meta interview",
        "startup interview",

        # Question types
        "behavioral interview questions answers",
        "tell me about yourself interview",
        "system design interview",
        "leadership interview questions",
    ]

    # Known interview channels
    INTERVIEW_CHANNELS = [
        "Exponent",  # Tech interview prep
        "IGotAnOffer",  # Case interviews
        "Clément Mihailescu",  # Algo expert
        "TechLead",  # Tech interviews
        "Dan Croitor",  # Interview prep
        "A Life Engineered",  # Engineering career
        "Jeff Su",  # Career advice
    ]

    def __init__(self):
        self.parser = InterviewTranscriptParser()
        self.analyzer = InterviewFlowAnalyzer()

    async def search_interview_videos(self, query: str, max_results: int = 10) -> list[dict]:
        """Search YouTube for interview videos"""
        # Note: This requires YouTube Data API key for full functionality
        # For now, we return curated video IDs

        # Curated list of high-quality mock interview videos
        curated_videos = {
            "mock software engineer interview": [
                {"id": "1qw5ITr3k9E", "title": "Google Software Engineer Mock Interview"},
                {"id": "XKu_SEDAykw", "title": "Amazon Coding Interview"},
            ],
            "mock behavioral interview": [
                {"id": "PJKYqLP6MRE", "title": "Amazon Leadership Principles Interview"},
                {"id": "CpcxVE5JIX4", "title": "Tell Me About Yourself - Example"},
            ],
            "mock product manager interview": [
                {"id": "se6Soyi2k0U", "title": "Google PM Interview"},
                {"id": "ULdGv2F5xkA", "title": "Product Sense Interview"},
            ],
        }

        return curated_videos.get(query, [])[:max_results]

    async def get_video_transcript(self, video_id: str) -> Optional[tuple[list[dict], dict]]:
        """Get transcript and metadata for a YouTube video"""
        try:
            # Get transcript using new API
            ytt = YouTubeTranscriptApi()
            transcript_list = ytt.fetch(video_id)

            # Convert to dict format
            segments = [{'text': seg.text, 'start': seg.start, 'duration': seg.duration} for seg in transcript_list]

            # Get video metadata (would need API key for full metadata)
            metadata = {
                'video_id': video_id,
                'url': f'https://www.youtube.com/watch?v={video_id}',
                'title': f'Video {video_id}',  # Would come from API
            }

            return segments, metadata

        except Exception as e:
            print(f"  [WARN] Could not get transcript for {video_id}: {e}")
            return None

    async def collect_single_video(self, video_id: str, job_role: str = None, level: str = None) -> Optional[InterviewTranscript]:
        """Collect and parse a single video transcript"""
        result = await self.get_video_transcript(video_id)
        if not result:
            return None

        segments_raw, metadata = result

        # Combine into full transcript
        full_transcript = ' '.join([s['text'] for s in segments_raw])

        # Calculate duration
        if segments_raw:
            last_seg = segments_raw[-1]
            duration = int(last_seg.get('start', 0) + last_seg.get('duration', 0))
        else:
            duration = None

        # Parse segments
        parsed_segments = self.parser.parse_transcript(full_transcript, segments_raw)

        # Analyze flow
        flow = self.analyzer.analyze(parsed_segments, duration)

        return InterviewTranscript(
            source_type='youtube',
            source_id=video_id,
            source_url=metadata['url'],
            source_title=metadata['title'],
            full_transcript=full_transcript,
            duration_seconds=duration,
            job_role=job_role,
            level=level,
            segments=parsed_segments,
            flow=flow
        )

    async def collect_from_search(self, query: str, max_videos: int = 5) -> list[InterviewTranscript]:
        """Collect transcripts from search results"""
        transcripts = []

        # Infer role/level from query
        role, level = self._infer_role_level(query)

        videos = await self.search_interview_videos(query, max_videos)

        for video in videos:
            print(f"  Processing: {video.get('title', video['id'])}")
            transcript = await self.collect_single_video(
                video['id'],
                job_role=role,
                level=level
            )
            if transcript:
                transcripts.append(transcript)

        return transcripts

    def _infer_role_level(self, query: str) -> tuple[Optional[str], Optional[str]]:
        """Infer job role and level from search query"""
        query_lower = query.lower()

        # Role inference
        role = None
        role_keywords = {
            'software_eng': ['software', 'engineer', 'developer', 'coding', 'swe'],
            'pm': ['product manager', 'pm', 'product'],
            'data_scientist': ['data scientist', 'data science', 'ml', 'machine learning'],
            'sdr': ['sales', 'sdr', 'bdr'],
            'ux_designer': ['ux', 'design', 'designer'],
        }
        for role_slug, keywords in role_keywords.items():
            if any(kw in query_lower for kw in keywords):
                role = role_slug
                break

        # Level inference
        level = None
        level_keywords = {
            'junior': ['junior', 'entry', 'new grad', 'intern'],
            'mid': ['mid', 'mid-level'],
            'senior': ['senior', 'sr'],
            'staff': ['staff', 'principal'],
            'manager': ['manager', 'engineering manager', 'em'],
        }
        for level_slug, keywords in level_keywords.items():
            if any(kw in query_lower for kw in keywords):
                level = level_slug
                break

        return role, level


class CuratedInterviewTemplates:
    """Provides curated interview templates and examples"""

    TEMPLATES = {
        ('software_eng', 'junior'): {
            'structure': {
                'sections': [
                    {'name': 'warmup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 2},
                    {'name': 'core', 'duration_pct': 60, 'question_types': ['technical', 'behavioral'], 'typical_questions': 5},
                    {'name': 'depth', 'duration_pct': 20, 'question_types': ['technical'], 'typical_questions': 2},
                    {'name': 'wrapup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 1}
                ],
                'transitions': [
                    "Great, let's move on to some technical questions.",
                    "Now I'd like to understand your problem-solving approach.",
                    "Let's dive a bit deeper into that.",
                    "Before we wrap up, do you have any questions for me?"
                ],
                'followup_triggers': [
                    "Can you walk me through your thought process?",
                    "What other approaches did you consider?",
                    "How would you test that solution?"
                ],
                'pacing': {'questions_per_10min': 3, 'pause_between_questions_seconds': 5}
            },
            'sample_questions': [
                {'section': 'warmup', 'type': 'general', 'text': "Tell me about yourself and what drew you to software engineering."},
                {'section': 'core', 'type': 'technical', 'text': "Can you explain the difference between a stack and a queue?"},
                {'section': 'core', 'type': 'behavioral', 'text': "Tell me about a challenging project you worked on. What was your role?"},
                {'section': 'core', 'type': 'technical', 'text': "How would you reverse a linked list?"},
                {'section': 'depth', 'type': 'technical', 'text': "What's the time complexity of your solution? Can you optimize it?"},
                {'section': 'wrapup', 'type': 'general', 'text': "What questions do you have about the role or team?"}
            ]
        },

        ('software_eng', 'senior'): {
            'structure': {
                'sections': [
                    {'name': 'warmup', 'duration_pct': 10, 'question_types': ['general', 'behavioral'], 'typical_questions': 1},
                    {'name': 'core', 'duration_pct': 45, 'question_types': ['situational', 'behavioral'], 'typical_questions': 4},
                    {'name': 'depth', 'duration_pct': 35, 'question_types': ['technical', 'situational'], 'typical_questions': 3},
                    {'name': 'wrapup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 1}
                ],
                'transitions': [
                    "I'd like to understand how you approach technical leadership.",
                    "Let's discuss a system design scenario.",
                    "Tell me about how you've handled complex technical decisions.",
                    "Let's wrap up - what questions do you have?"
                ],
                'followup_triggers': [
                    "How did you drive alignment on that decision?",
                    "What were the tradeoffs you considered?",
                    "How did you mentor others through this?",
                    "What would you do differently in hindsight?"
                ],
                'pacing': {'questions_per_10min': 2, 'pause_between_questions_seconds': 10}
            },
            'sample_questions': [
                {'section': 'warmup', 'type': 'behavioral', 'text': "Walk me through a significant technical project you led."},
                {'section': 'core', 'type': 'situational', 'text': "Describe a time you had to make a difficult technical decision with incomplete information."},
                {'section': 'core', 'type': 'behavioral', 'text': "Tell me about a time you disagreed with a technical direction. How did you handle it?"},
                {'section': 'depth', 'type': 'technical', 'text': "Design a URL shortening service. Walk me through your approach."},
                {'section': 'depth', 'type': 'situational', 'text': "Your team is behind on a critical deadline. How do you approach this?"},
                {'section': 'wrapup', 'type': 'general', 'text': "What are you looking for in your next role?"}
            ]
        },

        ('pm', 'mid'): {
            'structure': {
                'sections': [
                    {'name': 'warmup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 1},
                    {'name': 'core', 'duration_pct': 55, 'question_types': ['situational', 'behavioral'], 'typical_questions': 5},
                    {'name': 'depth', 'duration_pct': 25, 'question_types': ['situational'], 'typical_questions': 2},
                    {'name': 'wrapup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 1}
                ],
                'transitions': [
                    "Let's dive into some product scenarios.",
                    "Now I want to understand your prioritization approach.",
                    "Let's go deeper on product strategy.",
                    "Final thoughts before we wrap up."
                ],
                'followup_triggers': [
                    "How would you measure success for that?",
                    "What data would you need to validate that assumption?",
                    "How would you communicate this to stakeholders?",
                    "What's the MVP version of this?"
                ],
                'pacing': {'questions_per_10min': 2.5, 'pause_between_questions_seconds': 8}
            },
            'sample_questions': [
                {'section': 'warmup', 'type': 'general', 'text': "Tell me about a product you've worked on that you're proud of."},
                {'section': 'core', 'type': 'situational', 'text': "How would you improve Instagram Stories?"},
                {'section': 'core', 'type': 'behavioral', 'text': "Tell me about a time you had to say no to a stakeholder request."},
                {'section': 'core', 'type': 'situational', 'text': "You have three features competing for engineering resources. How do you prioritize?"},
                {'section': 'depth', 'type': 'situational', 'text': "Design a product for elderly users to stay connected with family."},
                {'section': 'wrapup', 'type': 'general', 'text': "Why are you interested in this product area?"}
            ]
        },

        ('sdr', 'junior'): {
            'structure': {
                'sections': [
                    {'name': 'warmup', 'duration_pct': 15, 'question_types': ['general', 'behavioral'], 'typical_questions': 2},
                    {'name': 'core', 'duration_pct': 50, 'question_types': ['situational', 'behavioral'], 'typical_questions': 4},
                    {'name': 'depth', 'duration_pct': 25, 'question_types': ['situational'], 'typical_questions': 2},
                    {'name': 'wrapup', 'duration_pct': 10, 'question_types': ['general'], 'typical_questions': 1}
                ],
                'transitions': [
                    "Let's do some role-play scenarios.",
                    "I want to see how you handle objections.",
                    "Let's practice a cold call.",
                    "Great work! Any questions for me?"
                ],
                'followup_triggers': [
                    "What would you say next?",
                    "How would you handle that objection?",
                    "What's your goal for this call?",
                    "How would you follow up?"
                ],
                'pacing': {'questions_per_10min': 4, 'pause_between_questions_seconds': 3}
            },
            'sample_questions': [
                {'section': 'warmup', 'type': 'general', 'text': "What interests you about a career in sales?"},
                {'section': 'warmup', 'type': 'behavioral', 'text': "Tell me about a time you were persistent in achieving a goal."},
                {'section': 'core', 'type': 'situational', 'text': "Role-play: I'm a prospect who says 'We're happy with our current solution.' How do you respond?"},
                {'section': 'core', 'type': 'behavioral', 'text': "Describe a time you faced rejection. How did you handle it?"},
                {'section': 'depth', 'type': 'situational', 'text': "Let's do a cold call. I'll be the prospect. Go ahead and pitch."},
                {'section': 'wrapup', 'type': 'general', 'text': "How do you stay motivated when facing a lot of rejection?"}
            ]
        },
    }

    def get_template(self, role_slug: str, level_slug: str) -> Optional[dict]:
        """Get template for role+level combination"""
        return self.TEMPLATES.get((role_slug, level_slug))

    def get_all_templates(self) -> dict:
        """Get all available templates"""
        return self.TEMPLATES

    def get_sample_transcript(self, role_slug: str, level_slug: str) -> Optional[InterviewTranscript]:
        """Generate a sample transcript from template"""
        template = self.get_template(role_slug, level_slug)
        if not template:
            return None

        # Build synthetic transcript from sample questions
        segments = []
        transcript_parts = []

        for i, q in enumerate(template['sample_questions']):
            # Interviewer question
            segments.append(TranscriptSegment(
                segment_order=i * 2,
                speaker='interviewer',
                content=q['text'],
                section=q['section'],
                is_question=True,
                question_type=q['type']
            ))
            transcript_parts.append(f"Interviewer: {q['text']}")

            # Synthetic candidate response
            response = f"[Candidate response to {q['type']} question about {q['section']}]"
            segments.append(TranscriptSegment(
                segment_order=i * 2 + 1,
                speaker='candidate',
                content=response,
                section=q['section'],
                is_question=False
            ))
            transcript_parts.append(f"Candidate: {response}")

        full_transcript = '\n\n'.join(transcript_parts)

        # Analyze flow
        analyzer = InterviewFlowAnalyzer()
        flow = analyzer.analyze(segments, duration_seconds=30 * 60)  # Assume 30 min

        return InterviewTranscript(
            source_type='curated',
            source_id=f'{role_slug}_{level_slug}_template',
            source_url='',
            source_title=f'{role_slug.replace("_", " ").title()} {level_slug.title()} Interview Template',
            full_transcript=full_transcript,
            duration_seconds=30 * 60,
            job_role=role_slug,
            level=level_slug,
            segments=segments,
            flow=flow,
            quality_score=5
        )


# Test
if __name__ == "__main__":
    async def test():
        # Test parser
        parser = InterviewTranscriptParser()
        analyzer = InterviewFlowAnalyzer()

        sample_text = """
        Interviewer: Thanks for joining us today. Can you tell me a little about yourself?

        Candidate: Sure! I'm a software engineer with 3 years of experience. I've worked primarily on backend systems using Python and Go.

        Interviewer: Great! Tell me about a challenging project you worked on.

        Candidate: At my last company, I led the migration of our monolithic application to microservices. It was challenging because we had to maintain uptime while gradually moving services over.

        Interviewer: How did you handle disagreements within the team about the approach?

        Candidate: We had weekly architecture reviews where everyone could voice concerns. I made sure to document all decisions and the reasoning behind them.

        Interviewer: Let's dive into a technical question. How would you design a rate limiter?

        Candidate: I'd use a token bucket algorithm...

        Interviewer: Great, any questions for me?

        Candidate: Yes, what does a typical day look like on the team?
        """

        segments = parser.parse_transcript(sample_text)
        print(f"Parsed {len(segments)} segments")
        for seg in segments:
            print(f"  [{seg.section}] {seg.speaker}: {seg.content[:50]}... (Q: {seg.is_question}, Type: {seg.question_type})")

        flow = analyzer.analyze(segments, 30 * 60)
        print(f"\nFlow analysis:")
        print(f"  Total questions: {flow.total_questions}")
        print(f"  Style: {flow.interviewer_style}")
        print(f"  Sections: warmup={flow.warmup_pct}%, core={flow.core_pct}%, depth={flow.depth_pct}%, wrapup={flow.wrapup_pct}%")

        # Test curated templates
        print("\n--- Curated Templates ---")
        templates = CuratedInterviewTemplates()
        for key in templates.TEMPLATES.keys():
            role, level = key
            transcript = templates.get_sample_transcript(role, level)
            print(f"\n{role} {level}:")
            print(f"  Questions: {transcript.flow.total_questions}")
            print(f"  Style: {transcript.flow.interviewer_style}")

    asyncio.run(test())
