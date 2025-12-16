"""
Adaptive Learning Engine

This module implements the adaptive interview loop that:
1. Assesses user's current competency levels
2. Identifies weak areas from evaluation results
3. Generates targeted interviews focusing on weak areas
4. Tracks progress until competency thresholds are met
5. Regenerates interviews adaptively based on performance

The engine does NOT use LLM for content generation - it queries
the database for questions and uses deterministic algorithms
for session assembly.
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, AsyncGenerator
from enum import Enum
import uuid


class MasteryStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    DEVELOPING = "developing"
    MASTERED = "mastered"


@dataclass
class CompetencyMastery:
    """Tracks mastery status for a single competency."""
    competency_slug: str
    competency_name: str
    current_score: Optional[float] = None
    score_history: list[float] = field(default_factory=list)
    attempts: int = 0
    is_mastered: bool = False
    mastered_at: Optional[datetime] = None
    last_practiced: Optional[datetime] = None

    @property
    def status(self) -> MasteryStatus:
        if self.attempts == 0:
            return MasteryStatus.NOT_STARTED
        if self.is_mastered:
            return MasteryStatus.MASTERED
        if self.current_score and self.current_score >= 3.0:
            return MasteryStatus.DEVELOPING
        return MasteryStatus.IN_PROGRESS

    @property
    def progress_percentage(self) -> float:
        """Progress towards mastery (0-100)."""
        if self.is_mastered:
            return 100.0
        if self.current_score is None:
            return 0.0
        # Mastery at 4.0, scale 0-4 to 0-100
        return min(100.0, (self.current_score / 4.0) * 100)


@dataclass
class DimensionMastery:
    """Tracks mastery for a scoring dimension."""
    dimension_slug: str
    dimension_name: str
    current_score: Optional[float] = None
    score_history: list[float] = field(default_factory=list)
    is_weak: bool = False


@dataclass
class UserProgress:
    """Complete progress state for a user in a sector/role/level."""
    user_id: str
    sector_slug: str
    role_slug: str
    level_slug: str
    competencies: dict[str, CompetencyMastery] = field(default_factory=dict)
    dimensions: dict[str, DimensionMastery] = field(default_factory=dict)
    total_sessions: int = 0
    total_questions_answered: int = 0
    overall_score_trend: list[float] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def weak_competencies(self) -> list[str]:
        """Get competencies below mastery threshold, sorted by score (lowest first)."""
        unmastered = [
            (slug, m)
            for slug, m in self.competencies.items()
            if not m.is_mastered
        ]
        sorted_by_score = sorted(
            unmastered, key=lambda x: x[1].current_score or 0
        )
        return [slug for slug, _ in sorted_by_score]

    @property
    def weak_dimensions(self) -> list[str]:
        """Get dimensions marked as weak."""
        return [slug for slug, d in self.dimensions.items() if d.is_weak]

    @property
    def all_mastered(self) -> bool:
        """Check if all competencies are mastered."""
        return all(m.is_mastered for m in self.competencies.values())

    @property
    def mastery_percentage(self) -> float:
        """Percentage of competencies mastered."""
        if not self.competencies:
            return 0.0
        mastered = sum(1 for m in self.competencies.values() if m.is_mastered)
        return (mastered / len(self.competencies)) * 100


@dataclass
class AdaptiveSessionConfig:
    """Configuration for generating an adaptive session."""
    user_id: str
    sector_slug: str
    role_slug: str
    level_slug: str
    focus_competencies: list[str]
    focus_dimensions: list[str]
    competency_weights: dict[str, float] = field(default_factory=dict)
    question_count: int = 12
    difficulty_adjustment: int = 0  # -1, 0, +1
    include_review_questions: bool = True  # Include questions from past weak areas


@dataclass
class SessionQuestion:
    """A question in an adaptive session."""
    question_id: str
    question_text: str
    category: str
    competencies: list[str]
    difficulty: int
    section: str  # warmup, core, depth, wrapup
    order: int
    is_focus_question: bool  # True if targeting weak area
    followups: list[str] = field(default_factory=list)


@dataclass
class AdaptiveSession:
    """An adaptive interview session."""
    session_id: str
    config: AdaptiveSessionConfig
    questions: list[SessionQuestion]
    focus_areas: list[str]
    generated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SessionEvaluation:
    """Evaluation results for a completed session."""
    session_id: str
    question_scores: dict[str, float]  # question_id -> score
    competency_scores: dict[str, float]  # competency -> avg score
    dimension_scores: dict[str, float]  # dimension -> avg score
    overall_score: float
    overall_band: str
    strengths: list[str]
    improvements: list[str]
    newly_mastered: list[str] = field(default_factory=list)


@dataclass
class AdaptiveLoopResult:
    """Result of running the adaptive learning loop."""
    status: str  # "competency_achieved", "in_progress", "max_iterations"
    iterations_completed: int
    competencies_mastered: list[str]
    competencies_remaining: list[str]
    final_overall_score: float
    improvement_summary: str


class AdaptiveEngine:
    """
    Orchestrates the adaptive learning loop.

    This engine:
    1. Does NOT generate questions - queries database only
    2. Does NOT use LLM for session assembly - deterministic algorithms
    3. Uses LLM ONLY for response evaluation (via LLMEvaluator)
    4. Tracks progress and adjusts focus based on performance
    """

    # Mastery thresholds
    MASTERY_SCORE = 4.0  # Score needed for mastery
    CONSECUTIVE_REQUIRED = 3  # Sessions at threshold
    MAX_ITERATIONS = 10  # Prevent infinite loops
    WEAK_DIMENSION_THRESHOLD = 3.0  # Below this = weak

    # Question distribution
    FOCUS_PERCENTAGE = 0.4  # 40% on weak areas
    WARMUP_PERCENTAGE = 0.15
    CORE_PERCENTAGE = 0.50
    DEPTH_PERCENTAGE = 0.25
    WRAPUP_PERCENTAGE = 0.10

    def __init__(self, db_connection=None):
        self.db = db_connection
        self._progress_cache: dict[str, UserProgress] = {}

    async def get_user_progress(
        self, user_id: str, sector: str, role: str, level: str
    ) -> UserProgress:
        """Load or create user progress for sector/role/level."""
        cache_key = f"{user_id}:{sector}:{role}:{level}"

        if cache_key in self._progress_cache:
            return self._progress_cache[cache_key]

        # In production, load from database
        # For now, create new progress with sector competencies
        progress = UserProgress(
            user_id=user_id,
            sector_slug=sector,
            role_slug=role,
            level_slug=level,
        )

        # Load sector competencies
        competencies = await self._get_sector_competencies(sector)
        for comp in competencies:
            progress.competencies[comp["slug"]] = CompetencyMastery(
                competency_slug=comp["slug"],
                competency_name=comp["name"],
            )

        # Initialize dimensions
        default_dimensions = [
            ("relevance", "Relevance"),
            ("structure", "Structure & Clarity"),
            ("depth", "Depth for Level"),
            ("examples", "Examples & Evidence"),
            ("communication", "Communication"),
        ]
        for slug, name in default_dimensions:
            progress.dimensions[slug] = DimensionMastery(
                dimension_slug=slug,
                dimension_name=name,
            )

        self._progress_cache[cache_key] = progress
        return progress

    async def _get_sector_competencies(self, sector: str) -> list[dict]:
        """Get competencies for a sector (from database or defaults)."""
        # Sector-specific competency mappings
        sector_competencies = {
            "technology": [
                {"slug": "system_design", "name": "System Design"},
                {"slug": "algorithms", "name": "Algorithms & Data Structures"},
                {"slug": "code_quality", "name": "Code Quality"},
                {"slug": "technical_communication", "name": "Technical Communication"},
                {"slug": "problem_solving", "name": "Problem Solving"},
                {"slug": "collaboration", "name": "Collaboration"},
            ],
            "healthcare": [
                {"slug": "patient_care", "name": "Patient Care & Safety"},
                {"slug": "clinical_judgment", "name": "Clinical Judgment"},
                {"slug": "hipaa_compliance", "name": "HIPAA & Compliance"},
                {"slug": "documentation", "name": "Medical Documentation"},
                {"slug": "interdisciplinary", "name": "Interdisciplinary Collaboration"},
                {"slug": "crisis_response", "name": "Crisis Response"},
            ],
            "finance": [
                {"slug": "financial_modeling", "name": "Financial Modeling"},
                {"slug": "risk_assessment", "name": "Risk Assessment"},
                {"slug": "regulatory_compliance", "name": "Regulatory Compliance"},
                {"slug": "analytical_thinking", "name": "Analytical Thinking"},
                {"slug": "client_relations", "name": "Client Relations"},
                {"slug": "attention_to_detail", "name": "Attention to Detail"},
            ],
            "government": [
                {"slug": "public_service", "name": "Public Service Orientation"},
                {"slug": "compliance", "name": "Compliance & Regulations"},
                {"slug": "stakeholder_mgmt", "name": "Stakeholder Management"},
                {"slug": "policy_analysis", "name": "Policy Analysis"},
                {"slug": "documentation", "name": "Documentation & Reporting"},
                {"slug": "ethics", "name": "Ethics & Integrity"},
            ],
            "legal": [
                {"slug": "legal_research", "name": "Legal Research"},
                {"slug": "case_analysis", "name": "Case Analysis"},
                {"slug": "ethics", "name": "Legal Ethics"},
                {"slug": "client_communication", "name": "Client Communication"},
                {"slug": "negotiation", "name": "Negotiation"},
                {"slug": "attention_to_detail", "name": "Attention to Detail"},
            ],
            "education": [
                {"slug": "pedagogy", "name": "Pedagogy"},
                {"slug": "curriculum_design", "name": "Curriculum Design"},
                {"slug": "student_engagement", "name": "Student Engagement"},
                {"slug": "assessment", "name": "Assessment & Evaluation"},
                {"slug": "classroom_mgmt", "name": "Classroom Management"},
                {"slug": "adaptability", "name": "Adaptability"},
            ],
            "retail": [
                {"slug": "customer_service", "name": "Customer Service"},
                {"slug": "sales", "name": "Sales"},
                {"slug": "inventory_mgmt", "name": "Inventory Management"},
                {"slug": "merchandising", "name": "Merchandising"},
                {"slug": "team_leadership", "name": "Team Leadership"},
                {"slug": "problem_solving", "name": "Problem Solving"},
            ],
            "real_estate": [
                {"slug": "negotiation", "name": "Negotiation"},
                {"slug": "market_analysis", "name": "Market Analysis"},
                {"slug": "client_relations", "name": "Client Relations"},
                {"slug": "property_valuation", "name": "Property Valuation"},
                {"slug": "legal_compliance", "name": "Legal Compliance"},
                {"slug": "networking", "name": "Networking"},
            ],
            "hospitality": [
                {"slug": "guest_experience", "name": "Guest Experience"},
                {"slug": "operations", "name": "Operations Management"},
                {"slug": "crisis_mgmt", "name": "Crisis Management"},
                {"slug": "team_leadership", "name": "Team Leadership"},
                {"slug": "attention_to_detail", "name": "Attention to Detail"},
                {"slug": "multitasking", "name": "Multitasking"},
            ],
            "manufacturing": [
                {"slug": "process_optimization", "name": "Process Optimization"},
                {"slug": "safety", "name": "Safety & Compliance"},
                {"slug": "lean_manufacturing", "name": "Lean Manufacturing"},
                {"slug": "quality_control", "name": "Quality Control"},
                {"slug": "team_leadership", "name": "Team Leadership"},
                {"slug": "problem_solving", "name": "Problem Solving"},
            ],
            "construction": [
                {"slug": "project_planning", "name": "Project Planning"},
                {"slug": "site_safety", "name": "Site Safety"},
                {"slug": "regulatory_compliance", "name": "Regulatory Compliance"},
                {"slug": "budget_mgmt", "name": "Budget Management"},
                {"slug": "team_coordination", "name": "Team Coordination"},
                {"slug": "problem_solving", "name": "Problem Solving"},
            ],
            "logistics": [
                {"slug": "logistics_optimization", "name": "Logistics Optimization"},
                {"slug": "vendor_mgmt", "name": "Vendor Management"},
                {"slug": "forecasting", "name": "Demand Forecasting"},
                {"slug": "inventory_mgmt", "name": "Inventory Management"},
                {"slug": "problem_solving", "name": "Problem Solving"},
                {"slug": "attention_to_detail", "name": "Attention to Detail"},
            ],
            "media": [
                {"slug": "creative_direction", "name": "Creative Direction"},
                {"slug": "audience_engagement", "name": "Audience Engagement"},
                {"slug": "deadline_mgmt", "name": "Deadline Management"},
                {"slug": "storytelling", "name": "Storytelling"},
                {"slug": "collaboration", "name": "Collaboration"},
                {"slug": "adaptability", "name": "Adaptability"},
            ],
            "nonprofit": [
                {"slug": "mission_alignment", "name": "Mission Alignment"},
                {"slug": "donor_relations", "name": "Donor Relations"},
                {"slug": "impact_measurement", "name": "Impact Measurement"},
                {"slug": "fundraising", "name": "Fundraising"},
                {"slug": "volunteer_mgmt", "name": "Volunteer Management"},
                {"slug": "community_outreach", "name": "Community Outreach"},
            ],
        }

        # Default competencies if sector not found
        default = [
            {"slug": "communication", "name": "Communication"},
            {"slug": "problem_solving", "name": "Problem Solving"},
            {"slug": "teamwork", "name": "Teamwork"},
            {"slug": "leadership", "name": "Leadership"},
            {"slug": "adaptability", "name": "Adaptability"},
            {"slug": "time_management", "name": "Time Management"},
        ]

        return sector_competencies.get(sector, default)

    async def generate_adaptive_session(
        self, config: AdaptiveSessionConfig
    ) -> AdaptiveSession:
        """
        Generate an interview session adapted to user's weak areas.

        This method:
        1. Does NOT use LLM - purely database queries
        2. Weights question selection toward weak competencies
        3. Maintains proper interview flow (warmup -> core -> depth -> wrapup)
        """
        session_id = str(uuid.uuid4())
        questions = []
        used_question_ids = set()

        total = config.question_count

        # Calculate section sizes
        warmup_count = max(1, int(total * self.WARMUP_PERCENTAGE))
        wrapup_count = max(1, int(total * self.WRAPUP_PERCENTAGE))
        focus_count = int((total - warmup_count - wrapup_count) * self.FOCUS_PERCENTAGE)
        balanced_count = total - warmup_count - wrapup_count - focus_count

        order = 0

        # 1. Warmup questions (easy, general/behavioral)
        warmup_questions = await self._get_questions(
            sector=config.sector_slug,
            role=config.role_slug,
            level=config.level_slug,
            categories=["general", "behavioral"],
            difficulty_max=2,
            limit=warmup_count,
            exclude_ids=used_question_ids,
        )
        for q in warmup_questions:
            order += 1
            questions.append(SessionQuestion(
                question_id=q["id"],
                question_text=q["text"],
                category=q["category"],
                competencies=q.get("competencies", []),
                difficulty=q["difficulty"],
                section="warmup",
                order=order,
                is_focus_question=False,
                followups=q.get("followups", [])[:2],
            ))
            used_question_ids.add(q["id"])

        # 2. Focus questions (targeting weak competencies)
        if config.focus_competencies:
            per_competency = max(1, focus_count // len(config.focus_competencies[:3]))

            for competency in config.focus_competencies[:3]:
                focus_qs = await self._get_questions(
                    sector=config.sector_slug,
                    role=config.role_slug,
                    level=config.level_slug,
                    competency=competency,
                    difficulty_min=2 + config.difficulty_adjustment,
                    difficulty_max=4 + config.difficulty_adjustment,
                    limit=per_competency,
                    exclude_ids=used_question_ids,
                )
                for q in focus_qs:
                    order += 1
                    questions.append(SessionQuestion(
                        question_id=q["id"],
                        question_text=q["text"],
                        category=q["category"],
                        competencies=q.get("competencies", []),
                        difficulty=q["difficulty"],
                        section="core",
                        order=order,
                        is_focus_question=True,
                        followups=q.get("followups", [])[:3],
                    ))
                    used_question_ids.add(q["id"])

        # 3. Core balanced questions
        core_qs = await self._get_questions(
            sector=config.sector_slug,
            role=config.role_slug,
            level=config.level_slug,
            categories=["technical", "situational", "behavioral"],
            difficulty_min=2,
            difficulty_max=4,
            limit=balanced_count,
            exclude_ids=used_question_ids,
        )
        for q in core_qs:
            order += 1
            questions.append(SessionQuestion(
                question_id=q["id"],
                question_text=q["text"],
                category=q["category"],
                competencies=q.get("competencies", []),
                difficulty=q["difficulty"],
                section="core",
                order=order,
                is_focus_question=False,
                followups=q.get("followups", [])[:2],
            ))
            used_question_ids.add(q["id"])

        # Reorder: move harder questions to "depth" section
        core_questions = [q for q in questions if q.section == "core"]
        core_questions.sort(key=lambda x: x.difficulty, reverse=True)

        depth_count = int(len(core_questions) * 0.3)
        for q in core_questions[:depth_count]:
            q.section = "depth"

        # 4. Wrapup questions
        wrapup_qs = await self._get_questions(
            sector=config.sector_slug,
            role=config.role_slug,
            level=config.level_slug,
            categories=["general"],
            difficulty_max=2,
            limit=wrapup_count,
            exclude_ids=used_question_ids,
        )
        for q in wrapup_qs:
            order += 1
            questions.append(SessionQuestion(
                question_id=q["id"],
                question_text=q["text"],
                category=q["category"],
                competencies=q.get("competencies", []),
                difficulty=q["difficulty"],
                section="wrapup",
                order=order,
                is_focus_question=False,
                followups=[],
            ))
            used_question_ids.add(q["id"])

        # Sort by section order
        section_order = {"warmup": 0, "core": 1, "depth": 2, "wrapup": 3}
        questions.sort(key=lambda x: (section_order[x.section], x.order))

        # Renumber
        for i, q in enumerate(questions, 1):
            q.order = i

        return AdaptiveSession(
            session_id=session_id,
            config=config,
            questions=questions,
            focus_areas=config.focus_competencies[:3],
        )

    async def _get_questions(
        self,
        sector: str,
        role: str,
        level: str,
        categories: list[str] | None = None,
        competency: str | None = None,
        difficulty_min: int = 1,
        difficulty_max: int = 5,
        limit: int = 5,
        exclude_ids: set | None = None,
    ) -> list[dict]:
        """
        Query database for questions matching criteria.

        In production, this queries the actual database.
        For now, returns mock questions.
        """
        # Mock implementation - in production, query database
        mock_questions = [
            {
                "id": str(uuid.uuid4()),
                "text": f"Tell me about a time when you demonstrated {competency or 'leadership'}.",
                "category": categories[0] if categories else "behavioral",
                "difficulty": min(difficulty_max, max(difficulty_min, 3)),
                "competencies": [competency] if competency else ["leadership"],
                "followups": [
                    "What would you do differently?",
                    "How did you measure success?",
                ],
            }
            for _ in range(limit)
        ]

        return mock_questions

    async def update_progress(
        self,
        progress: UserProgress,
        evaluation: SessionEvaluation,
    ) -> list[str]:
        """
        Update user progress based on session evaluation.

        Returns list of newly mastered competencies.
        """
        newly_mastered = []

        # Update competency scores
        for competency_slug, score in evaluation.competency_scores.items():
            if competency_slug not in progress.competencies:
                continue

            mastery = progress.competencies[competency_slug]
            mastery.score_history.append(score)
            mastery.attempts += 1
            mastery.last_practiced = datetime.utcnow()

            # Keep last 5 scores
            if len(mastery.score_history) > 5:
                mastery.score_history = mastery.score_history[-5:]

            # Calculate rolling average
            mastery.current_score = sum(mastery.score_history) / len(mastery.score_history)

            # Check for mastery
            if not mastery.is_mastered:
                recent_scores = mastery.score_history[-self.CONSECUTIVE_REQUIRED:]
                if (
                    len(recent_scores) >= self.CONSECUTIVE_REQUIRED
                    and all(s >= self.MASTERY_SCORE for s in recent_scores)
                ):
                    mastery.is_mastered = True
                    mastery.mastered_at = datetime.utcnow()
                    newly_mastered.append(competency_slug)

        # Update dimension scores
        for dimension_slug, score in evaluation.dimension_scores.items():
            if dimension_slug not in progress.dimensions:
                continue

            dim = progress.dimensions[dimension_slug]
            dim.score_history.append(score)

            if len(dim.score_history) > 5:
                dim.score_history = dim.score_history[-5:]

            dim.current_score = sum(dim.score_history) / len(dim.score_history)
            dim.is_weak = dim.current_score < self.WEAK_DIMENSION_THRESHOLD

        # Update overall progress
        progress.total_sessions += 1
        progress.overall_score_trend.append(evaluation.overall_score)
        progress.updated_at = datetime.utcnow()

        return newly_mastered

    async def run_adaptive_loop(
        self,
        user_id: str,
        sector: str,
        role: str,
        level: str,
    ) -> AsyncGenerator[dict, list[dict]]:
        """
        Run the adaptive learning loop.

        This is a generator that:
        1. Yields sessions for the user to complete
        2. Receives responses via .asend()
        3. Evaluates and updates progress
        4. Continues until mastery or max iterations

        Usage:
            loop = engine.run_adaptive_loop(user_id, sector, role, level)
            session = await loop.asend(None)  # Get first session

            while True:
                responses = await get_user_responses(session)
                try:
                    result = await loop.asend(responses)
                    if result.get("status") == "complete":
                        break
                    session = result.get("next_session")
                except StopAsyncIteration:
                    break
        """
        progress = await self.get_user_progress(user_id, sector, role, level)

        for iteration in range(1, self.MAX_ITERATIONS + 1):
            # Check if already mastered
            if progress.all_mastered:
                yield {
                    "status": "competency_achieved",
                    "iteration": iteration,
                    "message": "All competencies mastered!",
                    "mastery_percentage": 100.0,
                }
                return

            # Identify weak areas
            weak_competencies = progress.weak_competencies[:3]
            weak_dimensions = progress.weak_dimensions[:3]

            # Generate adaptive session
            config = AdaptiveSessionConfig(
                user_id=user_id,
                sector_slug=sector,
                role_slug=role,
                level_slug=level,
                focus_competencies=weak_competencies,
                focus_dimensions=weak_dimensions,
                question_count=12,
            )

            session = await self.generate_adaptive_session(config)

            # Yield session and wait for responses
            responses = yield {
                "status": "session_ready",
                "iteration": iteration,
                "session": session,
                "focus_areas": weak_competencies,
                "mastery_percentage": progress.mastery_percentage,
            }

            if responses is None:
                # User cancelled
                yield {
                    "status": "cancelled",
                    "iteration": iteration,
                }
                return

            # Evaluate responses (in production, use LLMEvaluator)
            evaluation = await self._evaluate_session(session, responses)

            # Update progress
            newly_mastered = await self.update_progress(progress, evaluation)

            # Yield progress update
            yield {
                "status": "session_complete",
                "iteration": iteration,
                "evaluation": evaluation,
                "newly_mastered": newly_mastered,
                "mastery_percentage": progress.mastery_percentage,
                "remaining_competencies": [
                    c for c in progress.weak_competencies
                    if c not in newly_mastered
                ],
            }

        # Max iterations reached
        yield {
            "status": "max_iterations",
            "iterations_completed": self.MAX_ITERATIONS,
            "mastery_percentage": progress.mastery_percentage,
            "message": f"Completed {self.MAX_ITERATIONS} sessions. Continue practicing!",
        }

    async def _evaluate_session(
        self,
        session: AdaptiveSession,
        responses: list[dict],
    ) -> SessionEvaluation:
        """
        Evaluate a completed session.

        In production, this uses LLMEvaluator for each response.
        For now, returns mock evaluation.
        """
        # Mock evaluation - in production, call LLMEvaluator
        from llm_evaluator import LLMEvaluator, EvaluationInput, EvaluationContext
        from llm_evaluator import EvaluationRubric, CandidateResponse, QuestionCategory
        from llm_evaluator import get_default_rubric

        question_scores = {}
        competency_scores_raw: dict[str, list[float]] = {}
        dimension_scores_raw: dict[str, list[float]] = {}

        # evaluator = LLMEvaluator()

        for i, (question, response_data) in enumerate(
            zip(session.questions, responses)
        ):
            # Mock score - in production:
            # evaluation_input = EvaluationInput(...)
            # output, validation = await evaluator.evaluate(evaluation_input)

            mock_score = 3.5 + (i % 3) * 0.5  # Mock varying scores
            question_scores[question.question_id] = mock_score

            # Aggregate by competency
            for comp in question.competencies:
                if comp not in competency_scores_raw:
                    competency_scores_raw[comp] = []
                competency_scores_raw[comp].append(mock_score)

            # Mock dimension scores
            for dim in ["relevance", "structure", "depth", "examples", "communication"]:
                if dim not in dimension_scores_raw:
                    dimension_scores_raw[dim] = []
                dimension_scores_raw[dim].append(mock_score + (hash(dim) % 10 - 5) / 10)

        # Average scores
        competency_scores = {
            k: sum(v) / len(v) for k, v in competency_scores_raw.items()
        }
        dimension_scores = {
            k: sum(v) / len(v) for k, v in dimension_scores_raw.items()
        }

        overall_score = sum(question_scores.values()) / len(question_scores)

        return SessionEvaluation(
            session_id=session.session_id,
            question_scores=question_scores,
            competency_scores=competency_scores,
            dimension_scores=dimension_scores,
            overall_score=round(overall_score, 2),
            overall_band="meets_bar" if overall_score >= 3.0 else "developing",
            strengths=["Clear communication", "Good examples"],
            improvements=["Add more quantified results", "Deeper technical analysis"],
        )


# Convenience functions
async def start_adaptive_interview(
    user_id: str,
    sector: str,
    role: str,
    level: str,
) -> tuple[AdaptiveSession, UserProgress]:
    """Start an adaptive interview for a user."""
    engine = AdaptiveEngine()
    progress = await engine.get_user_progress(user_id, sector, role, level)

    config = AdaptiveSessionConfig(
        user_id=user_id,
        sector_slug=sector,
        role_slug=role,
        level_slug=level,
        focus_competencies=progress.weak_competencies[:3],
        focus_dimensions=progress.weak_dimensions[:3],
        question_count=12,
    )

    session = await engine.generate_adaptive_session(config)
    return session, progress


def get_supported_sectors() -> list[dict]:
    """Get list of all supported sectors."""
    return [
        {"slug": "technology", "name": "Technology", "icon": "laptop"},
        {"slug": "healthcare", "name": "Healthcare", "icon": "heart"},
        {"slug": "finance", "name": "Finance", "icon": "dollar"},
        {"slug": "government", "name": "Government", "icon": "building"},
        {"slug": "legal", "name": "Legal", "icon": "scale"},
        {"slug": "education", "name": "Education", "icon": "book"},
        {"slug": "retail", "name": "Retail", "icon": "shopping-cart"},
        {"slug": "real_estate", "name": "Real Estate", "icon": "home"},
        {"slug": "hospitality", "name": "Hospitality", "icon": "hotel"},
        {"slug": "manufacturing", "name": "Manufacturing", "icon": "cog"},
        {"slug": "construction", "name": "Construction", "icon": "hard-hat"},
        {"slug": "logistics", "name": "Logistics", "icon": "truck"},
        {"slug": "media", "name": "Media", "icon": "film"},
        {"slug": "nonprofit", "name": "Nonprofit", "icon": "hands-helping"},
    ]


if __name__ == "__main__":
    async def demo():
        print("=== Adaptive Interview Engine Demo ===\n")

        # 1. Get supported sectors
        sectors = get_supported_sectors()
        print("Supported Sectors:")
        for s in sectors:
            print(f"  - {s['name']} ({s['slug']})")

        # 2. Start adaptive interview
        print("\n--- Starting Interview ---")
        session, progress = await start_adaptive_interview(
            user_id="demo-user",
            sector="technology",
            role="software_eng",
            level="senior",
        )

        print(f"Session ID: {session.session_id}")
        print(f"Focus Areas: {session.focus_areas}")
        print(f"Question Count: {len(session.questions)}")
        print(f"\nQuestions:")
        for q in session.questions:
            focus = " [FOCUS]" if q.is_focus_question else ""
            print(f"  {q.order}. [{q.section}] {q.question_text[:60]}...{focus}")

        print(f"\nUser Progress:")
        print(f"  Mastery: {progress.mastery_percentage:.1f}%")
        print(f"  Weak Competencies: {progress.weak_competencies[:3]}")

    asyncio.run(demo())
