"""
Enhanced Scoring Models
Pydantic models for rubric-driven, evidence-based scoring
"""

from enum import Enum
from typing import Optional
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator
import re


# ============================================================================
# ENUMS
# ============================================================================

class ScoringDimension(str, Enum):
    """Standard scoring dimensions"""
    RELEVANCE = "relevance"
    STRUCTURE = "structure"
    DEPTH_FOR_LEVEL = "depth_for_level"
    CORRECTNESS = "correctness"
    REASONING_TRADEOFFS = "reasoning_tradeoffs"
    COMMUNICATION = "communication"
    OWNERSHIP = "ownership"
    IMPACT = "impact"
    PROFESSIONALISM = "professionalism"


class QuestionType(str, Enum):
    """Question types"""
    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SITUATIONAL = "situational"
    GENERAL = "general"


class CompanyType(str, Enum):
    """Company types for customization"""
    FAANG = "faang"
    STARTUP = "startup"
    ENTERPRISE = "enterprise"
    CONSULTING = "consulting"
    GENERAL = "general"


class OverallBand(str, Enum):
    """Overall performance bands"""
    NEEDS_WORK = "needs_work"          # 1.0-1.9
    DEVELOPING = "developing"           # 2.0-2.9
    MEETS_BAR = "meets_bar"             # 3.0-3.9
    STRONG = "strong"                   # 4.0-4.5
    EXCEPTIONAL = "exceptional"         # 4.5-5.0


class RecommendationType(str, Enum):
    """Practice recommendation types"""
    ASK_FOLLOWUP = "ask_followup"
    DRILL_COMPETENCY = "drill_competency"
    PRACTICE_DIMENSION = "practice_dimension"
    TRY_HARDER_QUESTIONS = "try_harder_questions"


class ScorerType(str, Enum):
    """Type of scorer used"""
    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


# ============================================================================
# EVIDENCE MODELS
# ============================================================================

class EvidenceQuote(BaseModel):
    """An exact quote from the answer text"""
    text: str
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None


class MissedSignal(BaseModel):
    """A rubric signal that wasn't demonstrated"""
    signal: str
    expected_for_score: int = 3  # What score level expects this


class RedFlagTriggered(BaseModel):
    """A red flag that was detected in the answer"""
    flag: str
    quote: Optional[str] = None
    severity: str = "medium"  # low, medium, high


# ============================================================================
# DIMENSION SCORE OUTPUT
# ============================================================================

class DimensionScoreOutput(BaseModel):
    """Score output for a single dimension with evidence"""
    dimension: ScoringDimension
    score: int = Field(..., ge=1, le=5)
    confidence: float = Field(..., ge=0.0, le=1.0)

    # Evidence from the answer
    evidence_quotes: list[EvidenceQuote] = []

    # What was missed
    missed_signals: list[MissedSignal] = []

    # Red flags triggered
    red_flags_triggered: list[RedFlagTriggered] = []

    # Feedback
    feedback: str = ""

    # Rubric anchor that matched
    matched_anchor: Optional[str] = None

    @field_validator('evidence_quotes', mode='before')
    @classmethod
    def parse_evidence_quotes(cls, v):
        if isinstance(v, list):
            return [
                EvidenceQuote(text=q) if isinstance(q, str) else q
                for q in v
            ]
        return v


# ============================================================================
# ANSWER SCORE OUTPUT (per question)
# ============================================================================

class AnswerScoreOutput(BaseModel):
    """Complete scoring output for a single answer"""
    # Identifiers
    question_id: UUID
    response_id: Optional[UUID] = None

    # Context
    role_slug: str
    level_slug: str
    industry_slug: Optional[str] = None
    company_type: Optional[CompanyType] = None
    question_type: QuestionType

    # Dimension scores
    scores: dict[ScoringDimension, int]

    # Confidence per dimension
    dimension_confidence: dict[ScoringDimension, float]

    # Evidence grouped by dimension
    evidence_quotes: dict[ScoringDimension, list[str]]

    # Missed signals grouped by dimension
    missed_signals: dict[ScoringDimension, list[str]]

    # Red flags
    red_flags_triggered: list[RedFlagTriggered] = []

    # Overall
    overall_score: float = Field(..., ge=1.0, le=5.0)
    overall_summary: str

    # Recommendations
    followup_recommendations: list['FollowupRecommendation'] = []

    # Metadata
    scorer_type: ScorerType = ScorerType.HYBRID
    rubric_version_id: Optional[UUID] = None

    @field_validator('overall_score', mode='before')
    @classmethod
    def round_overall(cls, v):
        return round(float(v), 2)


class FollowupRecommendation(BaseModel):
    """A recommended follow-up action"""
    type: RecommendationType
    target_id: Optional[UUID] = None  # followup_id or question_id
    target_slug: Optional[str] = None  # competency_slug or dimension
    reason: str


# ============================================================================
# SESSION AGGREGATION OUTPUT
# ============================================================================

class CompetencyScore(BaseModel):
    """Aggregated score for a competency"""
    competency_slug: str
    competency_name: str
    avg_score: float
    question_count: int
    evidence: list[str] = []


class DimensionAggregate(BaseModel):
    """Aggregated score for a dimension across session"""
    dimension: ScoringDimension
    avg_score: float
    min_score: int
    max_score: int
    response_count: int


class StrengthGap(BaseModel):
    """A strength or gap identified"""
    category: str  # dimension or competency
    slug: str
    avg_score: float
    evidence: list[str] = []


class PracticePlanItem(BaseModel):
    """A single item in the practice plan"""
    focus_area: str
    priority: int  # 1-5, 1 is highest
    reason: str
    recommended_question_ids: list[UUID] = []
    difficulty_range: tuple[int, int] = (1, 5)


class SessionAggregationOutput(BaseModel):
    """Complete session-level scoring aggregation"""
    session_id: UUID

    # Competency totals
    competency_totals: list[CompetencyScore]

    # Dimension aggregates
    dimension_aggregates: dict[ScoringDimension, DimensionAggregate]

    # Analysis
    top_strengths: list[StrengthGap]
    top_gaps: list[StrengthGap]

    # Overall
    overall_score: float
    overall_band: OverallBand
    summary: str

    # Practice plan
    practice_plan: list[PracticePlanItem]

    # Recommended next session
    next_session_focus: list[str]
    recommended_question_ids: list[UUID]
    difficulty_band: tuple[int, int]

    @field_validator('overall_band', mode='before')
    @classmethod
    def determine_band(cls, v, info):
        if isinstance(v, OverallBand):
            return v
        # Calculate from overall_score if not provided
        score = info.data.get('overall_score', 3.0)
        if score < 2.0:
            return OverallBand.NEEDS_WORK
        elif score < 3.0:
            return OverallBand.DEVELOPING
        elif score < 4.0:
            return OverallBand.MEETS_BAR
        elif score < 4.5:
            return OverallBand.STRONG
        else:
            return OverallBand.EXCEPTIONAL


# ============================================================================
# INPUT MODELS
# ============================================================================

class ScoreAnswerRequest(BaseModel):
    """Request to score an answer"""
    session_id: UUID
    question_id: UUID
    response_id: Optional[UUID] = None
    answer_text: str

    # Context (optional - will be looked up if not provided)
    role_slug: Optional[str] = None
    level_slug: Optional[str] = None
    industry_slug: Optional[str] = None
    company_type: Optional[CompanyType] = None
    question_type: Optional[QuestionType] = None

    # Question rubric (optional - will be looked up if not provided)
    rubric_good_signals: Optional[list[str]] = None
    rubric_red_flags: Optional[list[str]] = None

    # Scoring options
    use_llm: bool = True
    include_followups: bool = True


class GetSessionScoreRequest(BaseModel):
    """Request to get session-level scoring"""
    session_id: UUID
    include_practice_plan: bool = True
    include_recommendations: bool = True


# ============================================================================
# RUBRIC MODELS
# ============================================================================

class BARSAnchor(BaseModel):
    """A single BARS anchor for a dimension"""
    dimension_slug: str
    level_slug: Optional[str] = None
    role_slug: Optional[str] = None

    score_1_anchor: str
    score_2_anchor: str
    score_3_anchor: str
    score_4_anchor: str
    score_5_anchor: str

    score_1_signals: list[str] = []
    score_3_signals: list[str] = []
    score_5_signals: list[str] = []


class RubricContext(BaseModel):
    """Full rubric context for scoring"""
    question_id: UUID
    question_text: str
    question_type: QuestionType

    role_slug: str
    role_name: str
    level_slug: str
    level_name: str
    industry_slug: Optional[str] = None
    company_type: Optional[CompanyType] = None

    # Question-specific rubric
    good_signals: list[str] = []
    red_flags: list[str] = []
    ideal_answer_elements: list[str] = []
    competency: Optional[str] = None

    # BARS anchors for each applicable dimension
    bars_anchors: dict[ScoringDimension, BARSAnchor] = {}

    # Weights
    dimension_weights: dict[ScoringDimension, float] = {}


# ============================================================================
# DETERMINISTIC SCORING FEATURES
# ============================================================================

class DeterministicFeatures(BaseModel):
    """Features extracted by deterministic analysis"""
    # Basic checks
    answer_length: int
    word_count: int
    sentence_count: int

    # Structure checks
    has_star_structure: bool = False
    star_components_found: list[str] = []  # ['situation', 'task', 'action', 'result']

    # Content checks
    has_quantified_impact: bool = False
    quantified_metrics: list[str] = []  # ["15%", "$1M", "3x"]

    has_tradeoffs_mentioned: bool = False
    tradeoff_phrases: list[str] = []

    has_edge_cases: bool = False
    edge_case_phrases: list[str] = []

    # Red flag checks
    uses_excessive_filler: bool = False
    filler_count: int = 0

    blames_others: bool = False
    blame_phrases: list[str] = []

    # Relevance check (keyword overlap with question)
    question_keyword_coverage: float = 0.0

    # Detected competencies
    detected_competencies: list[str] = []


# ============================================================================
# VALIDATION HELPERS
# ============================================================================

def validate_evidence_in_answer(evidence: str, answer_text: str) -> bool:
    """Validate that evidence quote exists in answer text"""
    # Normalize both for comparison
    normalized_evidence = re.sub(r'\s+', ' ', evidence.lower().strip())
    normalized_answer = re.sub(r'\s+', ' ', answer_text.lower())

    # Check for exact or near-exact match
    if normalized_evidence in normalized_answer:
        return True

    # Check for partial match (at least 80% of words present in order)
    evidence_words = normalized_evidence.split()
    if len(evidence_words) < 3:
        return normalized_evidence in normalized_answer

    # Look for subsequence match
    answer_words = normalized_answer.split()
    matches = 0
    j = 0
    for word in evidence_words:
        while j < len(answer_words):
            if word == answer_words[j]:
                matches += 1
                j += 1
                break
            j += 1

    return matches / len(evidence_words) >= 0.8


def calculate_overall_score(
    dimension_scores: dict[ScoringDimension, int],
    dimension_weights: dict[ScoringDimension, float]
) -> float:
    """Calculate weighted average overall score"""
    total_weight = 0.0
    weighted_sum = 0.0

    for dim, score in dimension_scores.items():
        weight = dimension_weights.get(dim, 1.0)
        weighted_sum += score * weight
        total_weight += weight

    if total_weight == 0:
        return 3.0  # Default to "meets bar"

    return round(weighted_sum / total_weight, 2)


def get_overall_band(score: float) -> OverallBand:
    """Determine overall band from score"""
    if score < 2.0:
        return OverallBand.NEEDS_WORK
    elif score < 3.0:
        return OverallBand.DEVELOPING
    elif score < 4.0:
        return OverallBand.MEETS_BAR
    elif score < 4.5:
        return OverallBand.STRONG
    else:
        return OverallBand.EXCEPTIONAL
