"""
YouTube Interview Transcript Scraper
Extracts interview questions and answers from YouTube video transcripts
"""

import re
import json
from typing import Optional
from dataclasses import dataclass
from youtube_transcript_api import YouTubeTranscriptApi
from googleapiclient.discovery import build
import httpx


@dataclass
class VideoInfo:
    video_id: str
    title: str
    channel: str
    description: str
    transcript: str
    view_count: int = 0
    duration: str = ""


@dataclass
class ExtractedQuestion:
    question_text: str
    answer_text: Optional[str]
    timestamp: Optional[str]
    source_video_id: str
    source_title: str
    category: str  # behavioral, technical, situational, general
    job_role: Optional[str]
    difficulty: int = 3


class YouTubeInterviewScraper:
    """Scrapes interview content from YouTube videos"""

    # Search queries for finding interview videos
    SEARCH_QUERIES = [
        "job interview questions and answers",
        "behavioral interview questions STAR method",
        "software engineer interview questions",
        "product manager interview questions",
        "data scientist interview questions",
        "sales interview questions answers",
        "HR interview questions",
        "tell me about yourself interview",
        "common interview questions",
        "tough interview questions",
        "Amazon interview questions",
        "Google interview questions",
        "mock interview practice",
        "interview tips and answers",
        "situational interview questions",
        "leadership interview questions",
        "customer service interview",
        "finance interview questions",
        "marketing interview questions",
        "project manager interview",
    ]

    # Patterns to identify questions in transcripts
    # Updated to work with unpunctuated YouTube auto-transcripts
    QUESTION_PATTERNS = [
        # With question marks (for properly punctuated transcripts)
        r"(?:question[:\s]+)?(?:tell me about|describe|explain|what|how|why|when|where|can you|have you|do you|did you|would you|could you)[^.?!]*\?",
        r"(?:question\s*\d*[:\s]+)[^.?!]+\?",
        r"(?:interviewer[:\s]+)[^.?!]+\?",
        # Without question marks (for auto-transcripts)
        r"(?:tell me about yourself)[^.]*(?:\s|$)",
        r"(?:tell me about a time when|tell me about a time)[^.]{10,100}",
        r"(?:what is your|what are your|what's your)[^.]{5,80}",
        r"(?:how would you|how do you|how did you)[^.]{10,100}",
        r"(?:why do you want|why are you|why did you)[^.]{10,80}",
        r"(?:describe a situation|describe a time|describe when)[^.]{10,100}",
        r"(?:can you walk me through|walk me through)[^.]{10,100}",
        r"(?:give me an example of|give an example)[^.]{10,80}",
        r"(?:where do you see yourself)[^.]{5,80}",
        r"(?:what would you do if)[^.]{10,100}",
    ]

    # Keywords indicating interview content
    INTERVIEW_KEYWORDS = [
        "interview", "interviewer", "candidate", "hiring", "job", "position",
        "tell me about yourself", "strengths", "weaknesses", "experience",
        "behavioral", "situational", "STAR", "situation", "task", "action", "result",
        "why should we hire", "where do you see yourself", "greatest achievement",
        "difficult situation", "conflict", "teamwork", "leadership"
    ]

    def __init__(self, youtube_api_key: Optional[str] = None):
        self.api_key = youtube_api_key
        self.youtube = None
        if youtube_api_key:
            self.youtube = build('youtube', 'v3', developerKey=youtube_api_key)

    def search_interview_videos(self, query: str, max_results: int = 10) -> list[dict]:
        """Search YouTube for interview-related videos"""
        if not self.youtube:
            print("[WARN] No YouTube API key - using fallback search")
            return self._fallback_search(query, max_results)

        try:
            request = self.youtube.search().list(
                q=query,
                part="snippet",
                type="video",
                maxResults=max_results,
                videoDuration="medium",  # 4-20 minutes
                relevanceLanguage="en",
                order="relevance"
            )
            response = request.execute()

            videos = []
            for item in response.get("items", []):
                videos.append({
                    "video_id": item["id"]["videoId"],
                    "title": item["snippet"]["title"],
                    "channel": item["snippet"]["channelTitle"],
                    "description": item["snippet"]["description"]
                })
            return videos
        except Exception as e:
            print(f"[ERROR] YouTube API search failed: {e}")
            return []

    def _fallback_search(self, query: str, max_results: int) -> list[dict]:
        """Fallback when no API key - returns curated video IDs"""
        # Curated list of high-quality interview videos
        curated_videos = [
            {"video_id": "1qw5ITr3k9E", "title": "Top 10 Job Interview Questions", "channel": "Don Georgevich"},
            {"video_id": "KukmClH1KoA", "title": "Interview Questions and Answers", "channel": "Self Made Millennial"},
            {"video_id": "kayOhGRcNt4", "title": "Tell Me About Yourself - Best Answer", "channel": "Dan Lok"},
            {"video_id": "es7XtrlsDIU", "title": "Google Interview Questions", "channel": "Clément Mihailescu"},
            {"video_id": "PJKYqLP6MRE", "title": "Amazon Leadership Principles Interview", "channel": "Dan Croitor"},
        ]
        return curated_videos[:max_results]

    def get_transcript(self, video_id: str) -> Optional[str]:
        """Get transcript for a YouTube video"""
        try:
            ytt = YouTubeTranscriptApi()
            transcript_list = ytt.fetch(video_id)

            # Combine transcript segments
            full_transcript = " ".join([
                segment.text for segment in transcript_list
            ])

            return full_transcript
        except Exception as e:
            print(f"[WARN] Could not get transcript for {video_id}: {e}")
            return None

    def get_transcript_with_timestamps(self, video_id: str) -> Optional[list[dict]]:
        """Get transcript with timestamps for each segment"""
        try:
            ytt = YouTubeTranscriptApi()
            transcript_list = ytt.fetch(video_id)
            # Convert to dict format for backward compatibility
            return [{'text': seg.text, 'start': seg.start, 'duration': seg.duration} for seg in transcript_list]
        except Exception as e:
            print(f"[WARN] Could not get transcript for {video_id}: {e}")
            return None

    def extract_questions_from_transcript(self, transcript: str, video_info: dict) -> list[ExtractedQuestion]:
        """Extract interview questions from transcript text"""
        questions = []

        # Normalize transcript
        transcript_lower = transcript.lower()

        # Check if this is actually interview content
        keyword_count = sum(1 for kw in self.INTERVIEW_KEYWORDS if kw.lower() in transcript_lower)
        if keyword_count < 3:
            print(f"[SKIP] Video doesn't appear to be interview content: {video_info.get('title', 'Unknown')}")
            return []

        # Extract questions using patterns
        for pattern in self.QUESTION_PATTERNS:
            matches = re.findall(pattern, transcript, re.IGNORECASE)
            for match in matches:
                # Clean up the question
                question = self._clean_question(match)
                if question and len(question) > 20 and len(question) < 500:
                    # Categorize the question
                    category = self._categorize_question(question)
                    job_role = self._detect_job_role(question, transcript)
                    difficulty = self._estimate_difficulty(question)

                    questions.append(ExtractedQuestion(
                        question_text=question,
                        answer_text=None,  # Could extract from following text
                        timestamp=None,
                        source_video_id=video_info.get("video_id", ""),
                        source_title=video_info.get("title", ""),
                        category=category,
                        job_role=job_role,
                        difficulty=difficulty
                    ))

        # Deduplicate similar questions
        questions = self._deduplicate_questions(questions)

        return questions

    def _clean_question(self, question: str) -> str:
        """Clean and normalize a question"""
        # Remove common prefixes
        prefixes = ["question:", "q:", "interviewer:", "question 1:", "question 2:"]
        q = question.strip()
        for prefix in prefixes:
            if q.lower().startswith(prefix):
                q = q[len(prefix):].strip()

        # Capitalize first letter
        if q:
            q = q[0].upper() + q[1:]

        # Ensure ends with question mark
        if q and not q.endswith("?"):
            q += "?"

        return q

    def _categorize_question(self, question: str) -> str:
        """Categorize question as behavioral, technical, situational, or general"""
        q_lower = question.lower()

        # Behavioral indicators (past experiences)
        behavioral_patterns = [
            "tell me about a time", "describe a situation", "give me an example",
            "have you ever", "what did you do when", "how did you handle",
            "describe when you", "tell me about when"
        ]
        if any(p in q_lower for p in behavioral_patterns):
            return "behavioral"

        # Situational indicators (hypothetical)
        situational_patterns = [
            "what would you do", "how would you handle", "imagine that",
            "suppose that", "if you were", "what if", "how would you approach"
        ]
        if any(p in q_lower for p in situational_patterns):
            return "situational"

        # Technical indicators
        technical_patterns = [
            "explain how", "what is the difference", "how does", "implement",
            "algorithm", "data structure", "code", "system design", "architecture",
            "technical", "programming", "database", "api"
        ]
        if any(p in q_lower for p in technical_patterns):
            return "technical"

        # Default to general
        return "general"

    def _detect_job_role(self, question: str, context: str) -> Optional[str]:
        """Detect if question is specific to a job role"""
        combined = (question + " " + context).lower()

        role_keywords = {
            "Software Engineer": ["software", "developer", "programming", "code", "engineer"],
            "Product Manager": ["product manager", "product management", "roadmap", "stakeholder"],
            "Data Scientist": ["data scientist", "machine learning", "analytics", "data analysis"],
            "Marketing Manager": ["marketing", "campaign", "brand", "digital marketing"],
            "Sales Representative": ["sales", "quota", "client", "revenue", "deals"],
            "Project Manager": ["project manager", "agile", "scrum", "deliverables"],
            "UX Designer": ["ux", "user experience", "design", "wireframe", "prototype"],
            "Financial Analyst": ["finance", "financial", "accounting", "budget", "forecast"],
        }

        for role, keywords in role_keywords.items():
            if any(kw in combined for kw in keywords):
                return role

        return None  # General question applicable to all roles

    def _estimate_difficulty(self, question: str) -> int:
        """Estimate difficulty level 1-5"""
        q_lower = question.lower()

        # Easy questions (1-2)
        easy_patterns = ["tell me about yourself", "why this company", "your strengths"]
        if any(p in q_lower for p in easy_patterns):
            return 2

        # Hard questions (4-5)
        hard_patterns = [
            "failed", "mistake", "conflict", "difficult", "challenging",
            "disagree with your manager", "ethical dilemma", "fired"
        ]
        if any(p in q_lower for p in hard_patterns):
            return 4

        # Default medium
        return 3

    def _deduplicate_questions(self, questions: list[ExtractedQuestion]) -> list[ExtractedQuestion]:
        """Remove duplicate or very similar questions"""
        seen = set()
        unique = []

        for q in questions:
            # Normalize for comparison
            normalized = re.sub(r'[^a-z\s]', '', q.question_text.lower())
            normalized = ' '.join(normalized.split()[:10])  # First 10 words

            if normalized not in seen:
                seen.add(normalized)
                unique.append(q)

        return unique

    async def collect_from_search(self, query: str, max_videos: int = 5) -> list[ExtractedQuestion]:
        """Collect questions from YouTube search results"""
        all_questions = []

        print(f"\n[SEARCH] Searching YouTube for: {query}")
        videos = self.search_interview_videos(query, max_videos)

        for video in videos:
            print(f"  [VIDEO] Processing: {video['title'][:50]}...")

            transcript = self.get_transcript(video["video_id"])
            if transcript:
                questions = self.extract_questions_from_transcript(transcript, video)
                print(f"    [OK] Extracted {len(questions)} questions")
                all_questions.extend(questions)
            else:
                print(f"    [SKIP] No transcript available")

        return all_questions

    async def collect_all(self, max_videos_per_query: int = 3) -> list[ExtractedQuestion]:
        """Collect questions from all predefined search queries"""
        all_questions = []

        for query in self.SEARCH_QUERIES:
            questions = await self.collect_from_search(query, max_videos_per_query)
            all_questions.extend(questions)

        # Final deduplication across all sources
        all_questions = self._deduplicate_questions(all_questions)

        print(f"\n[DONE] Total unique questions collected: {len(all_questions)}")
        return all_questions


# Standalone test
if __name__ == "__main__":
    import asyncio

    async def test():
        scraper = YouTubeInterviewScraper()

        # Test with a single known video
        print("Testing YouTube scraper...")
        transcript = scraper.get_transcript("1qw5ITr3k9E")

        if transcript:
            print(f"Transcript length: {len(transcript)} chars")
            questions = scraper.extract_questions_from_transcript(
                transcript,
                {"video_id": "1qw5ITr3k9E", "title": "Test Video"}
            )
            print(f"Extracted {len(questions)} questions:")
            for q in questions[:5]:
                print(f"  - [{q.category}] {q.question_text[:80]}...")

    asyncio.run(test())
