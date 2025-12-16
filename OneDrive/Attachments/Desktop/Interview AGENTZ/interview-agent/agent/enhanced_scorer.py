"""
Enhanced Scoring Engine for Interview Agent

This module provides advanced scoring capabilities that:
1. Integrate sector-specific scoring signals from the database
2. Apply role and level-specific scoring criteria
3. Detect STAR elements in behavioral responses
4. Score competency demonstrations
5. Combine deterministic and LLM-based scoring for accuracy

The scoring system follows a multi-layer approach:
- Layer 1: Deterministic analysis (STAR, keywords, structure)
- Layer 2: Sector/role-specific signals
- Layer 3: LLM evaluation with calibrated prompts
- Layer 4: Guardrail validation and adjustments
"""

import os
import re
import json
import asyncio
from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


# ============================================================================
# DATA CLASSES
# ============================================================================

@dataclass
class STARAnalysis:
    """Analysis of STAR elements in a response"""
    situation_detected: bool = False
    situation_text: str = ""
    situation_score: float = 0.0

    task_detected: bool = False
    task_text: str = ""
    task_score: float = 0.0

    action_detected: bool = False
    action_text: str = ""
    action_score: float = 0.0

    result_detected: bool = False
    result_text: str = ""
    result_score: float = 0.0

    has_metrics: bool = False
    metrics_found: list = field(default_factory=list)

    overall_star_score: float = 0.0
    star_completeness: float = 0.0  # 0-1 scale

    def compute_scores(self):
        """Compute overall STAR metrics"""
        elements = [
            self.situation_detected,
            self.task_detected,
            self.action_detected,
            self.result_detected
        ]
        self.star_completeness = sum(elements) / 4.0

        element_scores = [
            self.situation_score,
            self.task_score,
            self.action_score * 1.5,  # Weight actions higher
            self.result_score * 1.3   # Weight results higher
        ]
        weights = [1.0, 1.0, 1.5, 1.3]

        if sum(weights) > 0:
            self.overall_star_score = sum(element_scores) / sum(weights)

        # Bonus for metrics
        if self.has_metrics:
            self.overall_star_score = min(5.0, self.overall_star_score + 0.5)


@dataclass
class CompetencyScore:
    """Score for a specific competency"""
    competency_slug: str
    competency_name: str
    detected: bool
    score: float  # 1-5 scale
    evidence: list = field(default_factory=list)
    weight: float = 1.0
    required_for_role: bool = False


@dataclass
class SectorSignalMatch:
    """A matched sector-specific signal"""
    signal_type: str  # positive, negative, required
    dimension_slug: str
    signal_text: str
    signal_weight: float
    matched: bool
    evidence: str = ""


@dataclass
class DimensionScore:
    """Score for a single dimension"""
    dimension_slug: str
    dimension_name: str
    score: float  # 1-5 scale
    confidence: float
    evidence: list = field(default_factory=list)
    reasoning: str = ""
    signal_matches: list = field(default_factory=list)


@dataclass
class EnhancedEvaluationResult:
    """Complete evaluation result with all scoring layers"""
    # Overall scores
    overall_score: float
    overall_band: str
    confidence: float

    # Layer scores
    dimension_scores: list  # List of DimensionScore
    competency_scores: list  # List of CompetencyScore
    star_analysis: Optional[STARAnalysis] = None

    # Sector-specific
    sector_signals_matched: list = field(default_factory=list)
    role_fit_score: float = 0.0
    level_appropriateness: float = 0.0

    # Feedback
    strengths: list = field(default_factory=list)
    improvements: list = field(default_factory=list)
    coaching_tips: list = field(default_factory=list)

    # Metadata
    scoring_method: str = "hybrid"  # deterministic, llm, hybrid
    guardrail_warnings: list = field(default_factory=list)


# ============================================================================
# STAR ANALYZER
# ============================================================================

class STARAnalyzer:
    """
    Advanced STAR format analyzer for behavioral responses.
    Detects and scores each STAR element with weighted importance.
    """

    # Enhanced patterns for STAR detection
    SITUATION_PATTERNS = [
        r'\b(situation|context|background|setting|scenario)\b',
        r'\b(at|in|during|when|while)\s+(my|the|a)\s+\w+\s+(job|company|project|team|role|position)',
        r'\b(was\s+(?:working|tasked|assigned|responsible|handling))',
        r'\b(faced\s+(?:a|an|the)\s+(?:challenge|problem|issue|situation))',
        r'\b((?:one|last|previous|few)\s+(?:time|day|week|month|year))',
        r'\b(there\s+was\s+(?:a|an)\s+(?:time|situation|instance))',
    ]

    TASK_PATTERNS = [
        r'\b(task|goal|objective|responsibility|mission|assignment)\b',
        r'\b((?:my|the)\s+(?:job|role|responsibility)\s+was)',
        r'\b(needed\s+to|had\s+to|was\s+asked\s+to|was\s+expected\s+to)',
        r'\b(the\s+(?:goal|objective|target)\s+was)',
        r'\b(i\s+was\s+(?:tasked|responsible|charged)\s+with)',
    ]

    ACTION_PATTERNS = [
        r'\b(i\s+(?:did|took|made|created|developed|implemented|led|initiated|organized|coordinated))',
        r'\b(i\s+(?:decided|chose|determined|resolved|addressed))',
        r'\b(my\s+(?:approach|strategy|solution)\s+was)',
        r'\b((?:first|then|next|finally),?\s+i)',
        r'\b(i\s+(?:started|began|proceeded)\s+(?:by|to|with))',
        r'\b(specifically,?\s+i)',
        r'\b(the\s+(?:steps|actions|measures)\s+i\s+took)',
    ]

    RESULT_PATTERNS = [
        r'\b(result|outcome|consequence|impact|effect)\b',
        r'\b(as\s+a\s+result)',
        r'\b((?:this|that|it)\s+(?:led\s+to|resulted\s+in|caused|enabled|allowed))',
        r'\b((?:we|i)\s+(?:achieved|accomplished|delivered|completed|succeeded))',
        r'\b(the\s+(?:project|initiative|effort)\s+(?:was|ended\s+up))',
        r'\b((?:ultimately|eventually|finally|in\s+the\s+end))',
    ]

    METRIC_PATTERNS = [
        r'\b(\d+(?:\.\d+)?)\s*%',  # Percentages
        r'\b\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:k|m|million|billion|thousand)?',  # Dollar amounts
        r'\b(\d+(?:,\d{3})*)\s+(?:users|customers|clients|employees|team\s+members|people)',  # Counts
        r'\b(\d+)\s*(?:x|times|fold)',  # Multipliers
        r'\b(reduced|increased|improved|grew|decreased)\s+(?:by\s+)?(\d+(?:\.\d+)?)',  # Changes
        r'\b(\d+)\s+(?:hours?|days?|weeks?|months?)',  # Time metrics
    ]

    FIRST_PERSON_ACTION = [
        r'\bi\s+\w+ed\b',  # Past tense verbs
        r'\bi\s+\w+ly\s+\w+ed\b',  # Adverb + past tense
    ]

    def analyze(self, response_text: str) -> STARAnalysis:
        """Analyze a response for STAR elements"""
        analysis = STARAnalysis()
        text_lower = response_text.lower()

        # Split into sentences for better analysis
        sentences = re.split(r'[.!?]+', response_text)

        # Detect each element
        analysis.situation_detected, analysis.situation_text, analysis.situation_score = \
            self._detect_element(text_lower, sentences, self.SITUATION_PATTERNS, "situation")

        analysis.task_detected, analysis.task_text, analysis.task_score = \
            self._detect_element(text_lower, sentences, self.TASK_PATTERNS, "task")

        analysis.action_detected, analysis.action_text, analysis.action_score = \
            self._detect_element(text_lower, sentences, self.ACTION_PATTERNS, "action")

        analysis.result_detected, analysis.result_text, analysis.result_score = \
            self._detect_element(text_lower, sentences, self.RESULT_PATTERNS, "result")

        # Detect metrics
        analysis.has_metrics, analysis.metrics_found = self._detect_metrics(response_text)

        # Compute overall scores
        analysis.compute_scores()

        return analysis

    def _detect_element(
        self,
        text_lower: str,
        sentences: list,
        patterns: list,
        element_type: str
    ) -> tuple[bool, str, float]:
        """Detect a STAR element and score it"""
        matches = []
        matched_sentences = []

        for pattern in patterns:
            found = re.findall(pattern, text_lower)
            if found:
                matches.extend(found)

        # Find sentences containing matches
        for sentence in sentences:
            sentence_lower = sentence.lower()
            for pattern in patterns:
                if re.search(pattern, sentence_lower):
                    matched_sentences.append(sentence.strip())
                    break

        detected = len(matches) > 0
        evidence_text = " | ".join(matched_sentences[:2]) if matched_sentences else ""

        # Score based on quality
        score = 0.0
        if detected:
            score = 2.0  # Base score for detection

            # Bonus for multiple instances
            if len(matches) > 1:
                score += 0.5

            # Bonus for specific details
            if element_type == "action" and self._has_first_person_actions(text_lower):
                score += 1.0

            # Bonus for clear sentences
            if len(matched_sentences) >= 2:
                score += 0.5

            # Cap at 5
            score = min(5.0, score + 1.0)  # Add base quality

        return detected, evidence_text, score

    def _has_first_person_actions(self, text_lower: str) -> bool:
        """Check for strong first-person action statements"""
        for pattern in self.FIRST_PERSON_ACTION:
            if re.search(pattern, text_lower):
                return True
        return False

    def _detect_metrics(self, text: str) -> tuple[bool, list]:
        """Detect quantifiable metrics in the response"""
        metrics = []

        for pattern in self.METRIC_PATTERNS:
            found = re.findall(pattern, text, re.IGNORECASE)
            for match in found:
                if isinstance(match, tuple):
                    metrics.append(" ".join(str(m) for m in match if m))
                else:
                    metrics.append(str(match))

        return len(metrics) > 0, metrics[:5]  # Return up to 5 metrics


# ============================================================================
# COMPETENCY DETECTOR
# ============================================================================

class CompetencyDetector:
    """
    Detects and scores competency demonstrations in responses.
    Uses keyword matching, phrase detection, and context analysis.
    """

    # Competency indicator patterns
    COMPETENCY_INDICATORS = {
        "leadership": {
            "keywords": ["led", "managed", "directed", "supervised", "coordinated", "organized", "delegated", "mentored", "guided", "empowered"],
            "phrases": ["took charge", "took the lead", "led the team", "managed a team", "was responsible for", "oversaw the", "spearheaded"],
            "weight": 1.2
        },
        "problem_solving": {
            "keywords": ["solved", "resolved", "fixed", "debugged", "analyzed", "diagnosed", "troubleshot", "identified", "addressed"],
            "phrases": ["found a solution", "figured out", "came up with", "root cause", "worked through", "solved the problem"],
            "weight": 1.1
        },
        "communication": {
            "keywords": ["communicated", "presented", "explained", "discussed", "collaborated", "negotiated", "persuaded", "facilitated"],
            "phrases": ["worked closely with", "kept stakeholders informed", "clear communication", "explained to", "presented to"],
            "weight": 1.0
        },
        "teamwork": {
            "keywords": ["collaborated", "partnered", "supported", "assisted", "contributed", "shared", "cooperated"],
            "phrases": ["worked with", "team effort", "together we", "cross-functional", "collaborated with"],
            "weight": 1.0
        },
        "adaptability": {
            "keywords": ["adapted", "adjusted", "pivoted", "changed", "flexible", "learned", "evolved"],
            "phrases": ["changed approach", "had to adapt", "learned quickly", "adjusted to", "pivoted when"],
            "weight": 1.0
        },
        "initiative": {
            "keywords": ["initiated", "proposed", "volunteered", "proactive", "started", "launched", "created"],
            "phrases": ["took initiative", "on my own", "without being asked", "suggested that we", "proposed a"],
            "weight": 1.1
        },
        "attention_to_detail": {
            "keywords": ["carefully", "thoroughly", "meticulously", "precisely", "accurately", "detailed"],
            "phrases": ["paid attention to", "double-checked", "quality assurance", "caught the", "noticed that"],
            "weight": 1.0
        },
        "time_management": {
            "keywords": ["prioritized", "scheduled", "deadline", "timely", "efficient", "organized"],
            "phrases": ["met the deadline", "ahead of schedule", "managed my time", "prioritized tasks", "under tight deadline"],
            "weight": 1.0
        },
        "technical_skills": {
            "keywords": ["implemented", "developed", "built", "designed", "coded", "architected", "optimized"],
            "phrases": ["technical solution", "built a", "developed a", "implemented a", "designed the"],
            "weight": 1.2
        },
        "customer_focus": {
            "keywords": ["customer", "client", "user", "stakeholder", "service", "satisfaction"],
            "phrases": ["customer needs", "client requirements", "user experience", "customer satisfaction", "served the customer"],
            "weight": 1.0
        },
        "analytical_skills": {
            "keywords": ["analyzed", "evaluated", "assessed", "measured", "data", "metrics", "insights"],
            "phrases": ["data analysis", "analyzed the", "based on data", "metrics showed", "evaluated the"],
            "weight": 1.1
        },
        "conflict_resolution": {
            "keywords": ["resolved", "mediated", "negotiated", "compromised", "reconciled"],
            "phrases": ["resolved the conflict", "worked it out", "found common ground", "mediated between", "addressed the disagreement"],
            "weight": 1.0
        },
        "creativity": {
            "keywords": ["creative", "innovative", "novel", "unique", "original", "invented"],
            "phrases": ["came up with", "creative solution", "thought outside", "new approach", "innovative way"],
            "weight": 1.0
        },
        "resilience": {
            "keywords": ["persevered", "overcame", "persisted", "resilient", "recovered", "bounced back"],
            "phrases": ["didn't give up", "kept going", "despite setbacks", "overcame the challenge", "pushed through"],
            "weight": 1.0
        },
        "decision_making": {
            "keywords": ["decided", "chose", "determined", "selected", "concluded", "judged"],
            "phrases": ["made the decision", "decided to", "weighed the options", "chose to", "determined that"],
            "weight": 1.1
        }
    }

    def detect_competencies(
        self,
        response_text: str,
        expected_competencies: list = None,
        sector_slug: str = None
    ) -> list:
        """Detect and score competencies in a response"""
        text_lower = response_text.lower()
        scores = []

        competencies_to_check = list(self.COMPETENCY_INDICATORS.keys())
        if expected_competencies:
            # Prioritize expected competencies
            competencies_to_check = list(expected_competencies) + [
                c for c in competencies_to_check if c not in expected_competencies
            ]

        for comp_slug in competencies_to_check:
            if comp_slug not in self.COMPETENCY_INDICATORS:
                continue

            indicators = self.COMPETENCY_INDICATORS[comp_slug]
            detected = False
            evidence = []
            score = 0.0

            # Check keywords
            keyword_count = 0
            for keyword in indicators["keywords"]:
                if keyword in text_lower:
                    keyword_count += 1
                    evidence.append(f"keyword: {keyword}")

            # Check phrases
            phrase_count = 0
            for phrase in indicators["phrases"]:
                if phrase in text_lower:
                    phrase_count += 1
                    evidence.append(f"phrase: {phrase}")

            # Calculate score
            if keyword_count > 0 or phrase_count > 0:
                detected = True
                # Base score
                score = 2.0
                # Bonus for multiple indicators
                score += min(keyword_count * 0.3, 1.0)
                score += min(phrase_count * 0.5, 1.5)
                # Cap at 5
                score = min(5.0, score)

            is_required = expected_competencies and comp_slug in expected_competencies

            scores.append(CompetencyScore(
                competency_slug=comp_slug,
                competency_name=comp_slug.replace("_", " ").title(),
                detected=detected,
                score=score if detected else 0.0,
                evidence=evidence[:3],  # Top 3 evidence items
                weight=indicators["weight"],
                required_for_role=is_required
            ))

        return scores


# ============================================================================
# SECTOR-SPECIFIC SCORER
# ============================================================================

class SectorSignalScorer:
    """
    Applies sector-specific scoring signals from the database.
    """

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None
        self._signals_cache = {}

    async def connect(self):
        """Create database connection"""
        if not self.pool:
            self.pool = await asyncpg.create_pool(self.database_url)

    async def close(self):
        """Close database connection"""
        if self.pool:
            await self.pool.close()
            self.pool = None

    async def get_sector_signals(
        self,
        sector_slug: str,
        role_slug: str = None
    ) -> list:
        """Get scoring signals for a sector/role"""
        cache_key = f"{sector_slug}:{role_slug or 'any'}"
        if cache_key in self._signals_cache:
            return self._signals_cache[cache_key]

        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT
                    signal_type, dimension_slug, signal_text,
                    signal_weight, applies_to_categories,
                    example_good, example_poor
                FROM sector_scoring_signals
                WHERE sector_slug = $1
                AND (role_slug = $2 OR role_slug IS NULL)
                AND is_active = true
                ORDER BY signal_weight DESC
            """, sector_slug, role_slug)

            signals = [dict(row) for row in rows]
            self._signals_cache[cache_key] = signals
            return signals

    def match_signals(
        self,
        response_text: str,
        signals: list,
        question_category: str
    ) -> list:
        """Match sector signals against a response"""
        text_lower = response_text.lower()
        matches = []

        for signal in signals:
            # Check if signal applies to this category
            applies_to = signal.get('applies_to_categories', [])
            if applies_to and question_category not in applies_to:
                continue

            signal_text = signal['signal_text'].lower()

            # Check for signal match
            matched = False
            evidence = ""

            # Direct phrase match
            if signal_text in text_lower:
                matched = True
                # Find the context
                idx = text_lower.find(signal_text)
                start = max(0, idx - 20)
                end = min(len(text_lower), idx + len(signal_text) + 20)
                evidence = response_text[start:end]
            else:
                # Keyword matching (any 3+ keywords from signal)
                signal_words = set(signal_text.split())
                text_words = set(text_lower.split())
                common = signal_words & text_words
                if len(common) >= 3 or len(common) >= len(signal_words) * 0.5:
                    matched = True
                    evidence = f"Keywords matched: {', '.join(common)}"

            matches.append(SectorSignalMatch(
                signal_type=signal['signal_type'],
                dimension_slug=signal['dimension_slug'],
                signal_text=signal['signal_text'],
                signal_weight=signal['signal_weight'],
                matched=matched,
                evidence=evidence
            ))

        return matches


# ============================================================================
# ENHANCED SCORING ENGINE
# ============================================================================

class EnhancedScoringEngine:
    """
    Main scoring engine that combines multiple scoring layers
    for accurate and sector-specific evaluation.
    """

    # Default dimension definitions
    DEFAULT_DIMENSIONS = [
        {
            "slug": "relevance",
            "name": "Relevance to Question",
            "weight": 1.0,
            "anchors": {
                1: "Does not address the question",
                3: "Addresses question with appropriate focus",
                5: "Exceptional response with additional insights"
            }
        },
        {
            "slug": "structure",
            "name": "Structure & Organization",
            "weight": 1.0,
            "anchors": {
                1: "Disorganized and hard to follow",
                3: "Clear organization with logical flow",
                5: "Masterful structure, compelling narrative"
            }
        },
        {
            "slug": "depth",
            "name": "Depth & Detail",
            "weight": 1.2,
            "anchors": {
                1: "Surface-level, lacks detail",
                3: "Appropriate depth for level",
                5: "Exceptional depth with nuanced insights"
            }
        },
        {
            "slug": "examples",
            "name": "Examples & Evidence",
            "weight": 1.1,
            "anchors": {
                1: "No concrete examples",
                3: "Relevant examples with context",
                5: "Multiple compelling examples with metrics"
            }
        },
        {
            "slug": "communication",
            "name": "Communication Clarity",
            "weight": 0.9,
            "anchors": {
                1: "Unclear and difficult to understand",
                3: "Clear and professional",
                5: "Exceptionally clear and engaging"
            }
        }
    ]

    def __init__(self, database_url: str = None, use_llm: bool = True):
        self.database_url = database_url or DATABASE_URL
        self.use_llm = use_llm
        self.star_analyzer = STARAnalyzer()
        self.competency_detector = CompetencyDetector()
        self.sector_scorer = SectorSignalScorer(database_url)
        self.pool = None

    async def connect(self):
        """Initialize connections"""
        if not self.pool:
            self.pool = await asyncpg.create_pool(self.database_url)
        await self.sector_scorer.connect()

    async def close(self):
        """Close connections"""
        if self.pool:
            await self.pool.close()
            self.pool = None
        await self.sector_scorer.close()

    async def evaluate(
        self,
        question_text: str,
        response_text: str,
        question_category: str,
        sector_slug: str = None,
        role_slug: str = None,
        level_slug: str = "mid",
        expected_competencies: list = None
    ) -> EnhancedEvaluationResult:
        """
        Perform comprehensive evaluation of a response.

        Args:
            question_text: The interview question
            response_text: Candidate's response
            question_category: behavioral, technical, situational, general
            sector_slug: Industry sector (optional)
            role_slug: Job role (optional)
            level_slug: Experience level
            expected_competencies: Competencies to look for

        Returns:
            EnhancedEvaluationResult with all scoring layers
        """
        await self.connect()

        # Initialize result
        result = EnhancedEvaluationResult(
            overall_score=0.0,
            overall_band="",
            confidence=0.0,
            dimension_scores=[],
            competency_scores=[],
            scoring_method="hybrid" if self.use_llm else "deterministic"
        )

        # Layer 1: Deterministic analysis
        # STAR analysis for behavioral questions
        if question_category == "behavioral":
            result.star_analysis = self.star_analyzer.analyze(response_text)

        # Layer 2: Competency detection
        result.competency_scores = self.competency_detector.detect_competencies(
            response_text,
            expected_competencies,
            sector_slug
        )

        # Layer 3: Sector-specific signals
        if sector_slug:
            signals = await self.sector_scorer.get_sector_signals(sector_slug, role_slug)
            result.sector_signals_matched = self.sector_scorer.match_signals(
                response_text, signals, question_category
            )

        # Layer 4: Dimension scoring
        result.dimension_scores = self._score_dimensions(
            response_text,
            question_category,
            result.star_analysis,
            result.competency_scores,
            result.sector_signals_matched,
            level_slug
        )

        # Calculate overall score
        result.overall_score, result.confidence = self._calculate_overall_score(
            result.dimension_scores,
            result.star_analysis,
            result.competency_scores,
            result.sector_signals_matched
        )

        # Determine band
        result.overall_band = self._get_band(result.overall_score)

        # Generate feedback
        result.strengths, result.improvements, result.coaching_tips = \
            self._generate_feedback(result, question_category, level_slug)

        # Calculate role fit
        result.role_fit_score = self._calculate_role_fit(
            result.competency_scores,
            expected_competencies
        )

        # Level appropriateness
        result.level_appropriateness = self._calculate_level_appropriateness(
            result.dimension_scores,
            result.star_analysis,
            level_slug
        )

        return result

    def _score_dimensions(
        self,
        response_text: str,
        question_category: str,
        star_analysis: Optional[STARAnalysis],
        competency_scores: list,
        sector_signals: list,
        level_slug: str
    ) -> list:
        """Score each evaluation dimension"""
        dimension_scores = []
        text_lower = response_text.lower()
        word_count = len(response_text.split())

        for dim in self.DEFAULT_DIMENSIONS:
            score = 3.0  # Start at acceptable
            evidence = []
            signal_matches = []

            if dim["slug"] == "relevance":
                # Basic relevance check
                if word_count >= 50:
                    score = 3.5
                if word_count >= 100:
                    score = 4.0
                if word_count < 30:
                    score = 2.0
                    evidence.append("Response is very brief")

            elif dim["slug"] == "structure":
                # Check for structure indicators
                structure_score = 3.0

                if star_analysis and star_analysis.star_completeness >= 0.75:
                    structure_score = 4.5
                    evidence.append("Strong STAR structure detected")
                elif star_analysis and star_analysis.star_completeness >= 0.5:
                    structure_score = 3.5
                    evidence.append("Partial STAR structure")

                # Check for transition words
                transitions = ["first", "then", "next", "finally", "however", "additionally", "as a result"]
                transition_count = sum(1 for t in transitions if t in text_lower)
                if transition_count >= 3:
                    structure_score += 0.5
                    evidence.append(f"Good use of transitions ({transition_count} found)")

                score = min(5.0, structure_score)

            elif dim["slug"] == "depth":
                # Depth based on word count and level
                level_factor = {"intern": 0.8, "junior": 0.9, "mid": 1.0, "senior": 1.1, "staff": 1.2}
                factor = level_factor.get(level_slug, 1.0)

                if word_count >= 150 * factor:
                    score = 4.5
                elif word_count >= 100 * factor:
                    score = 4.0
                elif word_count >= 75 * factor:
                    score = 3.5
                elif word_count >= 50 * factor:
                    score = 3.0
                else:
                    score = 2.5

                evidence.append(f"Word count: {word_count}")

            elif dim["slug"] == "examples":
                # Check for concrete examples
                example_indicators = [
                    "for example", "specifically", "instance", "one time",
                    "case in point", "to illustrate", "such as"
                ]
                example_count = sum(1 for e in example_indicators if e in text_lower)

                # Check for metrics
                has_metrics = star_analysis.has_metrics if star_analysis else False

                if has_metrics and example_count >= 1:
                    score = 4.5
                    evidence.append("Specific examples with metrics")
                elif has_metrics:
                    score = 4.0
                    evidence.append("Quantified results provided")
                elif example_count >= 2:
                    score = 4.0
                    evidence.append(f"Multiple examples provided ({example_count})")
                elif example_count >= 1:
                    score = 3.5
                    evidence.append("Example provided")
                else:
                    score = 2.5
                    evidence.append("No concrete examples detected")

            elif dim["slug"] == "communication":
                # Check for clear communication
                comm_score = 3.0

                # Sentence variety
                sentences = response_text.split('.')
                avg_sentence_length = word_count / max(len(sentences), 1)

                if 10 <= avg_sentence_length <= 25:
                    comm_score = 3.5
                    evidence.append("Good sentence length variety")

                # Professional language
                filler_words = ["um", "uh", "like", "you know", "basically", "i mean", "sort of", "kind of"]
                filler_count = sum(text_lower.count(f) for f in filler_words)
                if filler_count == 0:
                    comm_score += 0.5
                elif filler_count > 3:
                    comm_score -= 0.5
                    evidence.append("Some filler words detected")

                score = min(5.0, max(1.0, comm_score))

            # Apply sector signal adjustments
            for signal in sector_signals:
                if signal.matched and signal.dimension_slug == dim["slug"]:
                    signal_matches.append(signal)
                    if signal.signal_type == "positive":
                        score = min(5.0, score + signal.signal_weight * 0.3)
                    elif signal.signal_type == "negative":
                        score = max(1.0, score - signal.signal_weight * 0.5)

            dimension_scores.append(DimensionScore(
                dimension_slug=dim["slug"],
                dimension_name=dim["name"],
                score=round(score, 1),
                confidence=0.8,
                evidence=evidence,
                signal_matches=signal_matches
            ))

        return dimension_scores

    def _calculate_overall_score(
        self,
        dimension_scores: list,
        star_analysis: Optional[STARAnalysis],
        competency_scores: list,
        sector_signals: list
    ) -> tuple[float, float]:
        """Calculate weighted overall score and confidence"""
        if not dimension_scores:
            return 0.0, 0.0

        total_weight = 0.0
        weighted_sum = 0.0

        # Dimension scores
        for dim in self.DEFAULT_DIMENSIONS:
            dim_score = next(
                (d for d in dimension_scores if d.dimension_slug == dim["slug"]),
                None
            )
            if dim_score:
                weight = dim["weight"]
                weighted_sum += dim_score.score * weight
                total_weight += weight

        # STAR bonus for behavioral
        if star_analysis and star_analysis.star_completeness >= 0.75:
            weighted_sum += 0.3 * total_weight  # Small bonus

        # Competency bonus
        detected_count = sum(1 for c in competency_scores if c.detected)
        if detected_count >= 3:
            weighted_sum += 0.2 * total_weight

        overall = weighted_sum / total_weight if total_weight > 0 else 0.0

        # Calculate confidence based on evidence
        confidence = 0.7
        if star_analysis:
            confidence += 0.1
        if sector_signals:
            confidence += 0.1
        if len(dimension_scores) >= 4:
            confidence += 0.1

        return round(min(5.0, overall), 2), round(min(1.0, confidence), 2)

    def _get_band(self, score: float) -> str:
        """Get performance band from score"""
        if score >= 4.5:
            return "Exceptional"
        elif score >= 3.5:
            return "Strong"
        elif score >= 2.5:
            return "Developing"
        elif score >= 1.5:
            return "Needs Improvement"
        else:
            return "Unsatisfactory"

    def _calculate_role_fit(
        self,
        competency_scores: list,
        expected_competencies: list
    ) -> float:
        """Calculate how well the response fits the role requirements"""
        if not expected_competencies:
            return 0.5

        required_detected = 0
        for comp in competency_scores:
            if comp.required_for_role and comp.detected:
                required_detected += 1

        return required_detected / len(expected_competencies) if expected_competencies else 0.5

    def _calculate_level_appropriateness(
        self,
        dimension_scores: list,
        star_analysis: Optional[STARAnalysis],
        level_slug: str
    ) -> float:
        """Calculate if response is appropriate for experience level"""
        # Expected depth by level
        expected_depth = {
            "intern": 2.5,
            "junior": 3.0,
            "mid": 3.5,
            "senior": 4.0,
            "staff": 4.5,
            "manager": 4.0,
            "director": 4.5
        }

        depth_score = next(
            (d.score for d in dimension_scores if d.dimension_slug == "depth"),
            3.0
        )

        expected = expected_depth.get(level_slug, 3.5)

        # Score based on how close to expected
        diff = abs(depth_score - expected)
        if diff <= 0.5:
            return 1.0
        elif diff <= 1.0:
            return 0.8
        elif diff <= 1.5:
            return 0.6
        else:
            return 0.4

    def _generate_feedback(
        self,
        result: EnhancedEvaluationResult,
        question_category: str,
        level_slug: str
    ) -> tuple[list, list, list]:
        """Generate strengths, improvements, and coaching tips"""
        strengths = []
        improvements = []
        coaching_tips = []

        # Analyze dimension scores
        for dim in result.dimension_scores:
            if dim.score >= 4.0:
                strengths.append(f"Strong {dim.dimension_name.lower()}")
            elif dim.score <= 2.5:
                improvements.append(f"Improve {dim.dimension_name.lower()}")

        # STAR feedback for behavioral
        if question_category == "behavioral" and result.star_analysis:
            star = result.star_analysis
            if star.star_completeness >= 0.75:
                strengths.append("Excellent use of STAR format")
            elif star.star_completeness >= 0.5:
                strengths.append("Good STAR structure")
                missing = []
                if not star.situation_detected:
                    missing.append("Situation")
                if not star.task_detected:
                    missing.append("Task")
                if not star.action_detected:
                    missing.append("Action")
                if not star.result_detected:
                    missing.append("Result")
                if missing:
                    improvements.append(f"Complete STAR by adding: {', '.join(missing)}")
            else:
                improvements.append("Structure response using STAR format")
                coaching_tips.append("Use STAR: Situation, Task, Action, Result")

            if star.has_metrics:
                strengths.append("Quantified results effectively")
            else:
                coaching_tips.append("Add metrics to strengthen your results (%, $, time saved)")

        # Competency feedback
        detected_comps = [c for c in result.competency_scores if c.detected and c.required_for_role]
        if len(detected_comps) >= 2:
            comp_names = [c.competency_name for c in detected_comps[:3]]
            strengths.append(f"Demonstrated key competencies: {', '.join(comp_names)}")

        required_missing = [c for c in result.competency_scores if c.required_for_role and not c.detected]
        if required_missing:
            comp_names = [c.competency_name for c in required_missing[:2]]
            improvements.append(f"Show more evidence of: {', '.join(comp_names)}")

        # Sector signal feedback
        positive_matches = [s for s in result.sector_signals_matched if s.matched and s.signal_type == "positive"]
        if len(positive_matches) >= 2:
            strengths.append("Response aligns well with sector expectations")

        negative_matches = [s for s in result.sector_signals_matched if s.matched and s.signal_type == "negative"]
        if negative_matches:
            improvements.append("Avoid sector-inappropriate language or approaches")

        # Level-specific tips
        if level_slug in ["senior", "staff", "director"]:
            coaching_tips.append("Include strategic impact and leadership examples")
        elif level_slug in ["junior", "intern"]:
            coaching_tips.append("Focus on learning, initiative, and growth mindset")

        return strengths[:5], improvements[:5], coaching_tips[:3]


# ============================================================================
# MAIN FUNCTION
# ============================================================================

async def evaluate_response(
    question_text: str,
    response_text: str,
    question_category: str = "behavioral",
    sector_slug: str = None,
    role_slug: str = None,
    level_slug: str = "mid",
    expected_competencies: list = None
) -> EnhancedEvaluationResult:
    """
    Convenience function to evaluate a single response.

    Args:
        question_text: The interview question
        response_text: Candidate's response
        question_category: behavioral, technical, situational, general
        sector_slug: Industry sector
        role_slug: Job role
        level_slug: Experience level
        expected_competencies: Competencies to evaluate

    Returns:
        EnhancedEvaluationResult with complete scoring
    """
    engine = EnhancedScoringEngine(use_llm=False)

    try:
        result = await engine.evaluate(
            question_text=question_text,
            response_text=response_text,
            question_category=question_category,
            sector_slug=sector_slug,
            role_slug=role_slug,
            level_slug=level_slug,
            expected_competencies=expected_competencies
        )
        return result
    finally:
        await engine.close()


if __name__ == "__main__":
    async def test():
        question = "Tell me about a time when you had to lead a team through a difficult project."
        response = """
        In my previous role as a senior developer at TechCorp, we faced a critical challenge
        when our main payment system needed to be migrated to a new cloud architecture.
        The situation was particularly difficult because we had a tight 3-month deadline
        and zero tolerance for data loss, as we processed over $10 million in daily transactions.

        My task was to lead a team of 5 engineers through this migration while maintaining
        99.9% uptime. I was specifically responsible for the technical architecture and
        team coordination.

        I took several key actions to ensure success. First, I created a detailed migration
        plan with clear milestones and contingency procedures. Then, I organized daily
        standups to track progress and identify blockers early. When we discovered an
        unexpected schema conflict, I worked directly with the team to design a dual-write
        solution that allowed us to validate data consistency in both systems.

        The results exceeded expectations. We completed the migration 2 weeks ahead of
        schedule with zero downtime and no data loss. The new system reduced our
        infrastructure costs by 40% and improved API response times by 3x. The project
        was recognized by leadership, and the approach I developed became our standard
        migration playbook.
        """

        result = await evaluate_response(
            question_text=question,
            response_text=response,
            question_category="behavioral",
            sector_slug="technology",
            role_slug="software_engineer",
            level_slug="senior",
            expected_competencies=["leadership", "problem_solving", "communication"]
        )

        print("=" * 60)
        print("ENHANCED EVALUATION RESULTS")
        print("=" * 60)
        print(f"\nOverall Score: {result.overall_score}/5 ({result.overall_band})")
        print(f"Confidence: {result.confidence}")

        print("\n--- Dimension Scores ---")
        for dim in result.dimension_scores:
            print(f"  {dim.dimension_name}: {dim.score}/5")
            if dim.evidence:
                print(f"    Evidence: {dim.evidence[0]}")

        if result.star_analysis:
            print("\n--- STAR Analysis ---")
            print(f"  STAR Completeness: {result.star_analysis.star_completeness * 100:.0f}%")
            print(f"  Situation: {'Yes' if result.star_analysis.situation_detected else 'No'}")
            print(f"  Task: {'Yes' if result.star_analysis.task_detected else 'No'}")
            print(f"  Action: {'Yes' if result.star_analysis.action_detected else 'No'}")
            print(f"  Result: {'Yes' if result.star_analysis.result_detected else 'No'}")
            print(f"  Metrics Found: {result.star_analysis.metrics_found}")

        print("\n--- Competencies Detected ---")
        for comp in result.competency_scores:
            if comp.detected:
                req = " (Required)" if comp.required_for_role else ""
                print(f"  {comp.competency_name}: {comp.score}/5{req}")

        print("\n--- Feedback ---")
        print("  Strengths:")
        for s in result.strengths:
            print(f"    + {s}")
        print("  Improvements:")
        for i in result.improvements:
            print(f"    - {i}")
        print("  Coaching Tips:")
        for t in result.coaching_tips:
            print(f"    > {t}")

        print(f"\nRole Fit Score: {result.role_fit_score:.0%}")
        print(f"Level Appropriateness: {result.level_appropriateness:.0%}")

    asyncio.run(test())
