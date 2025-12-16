"""
Frontend API Routes
Endpoints specifically designed for the frontend prototype
"""

import os
import sys
from uuid import UUID, uuid4
from typing import Optional
from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

# Add agent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'agent'))

from ..lib.db import get_pool

router = APIRouter()


# ==============================================================================
# REQUEST/RESPONSE MODELS
# ==============================================================================

class SectorInfo(BaseModel):
    slug: str
    name: str
    description: str
    formality_level: str
    core_competencies: list[str] = []


class RoleInfo(BaseModel):
    slug: str
    name: str
    description: str
    sector: str


class LevelInfo(BaseModel):
    slug: str
    name: str
    description: str
    difficulty_min: int
    difficulty_max: int


class StartInterviewRequest(BaseModel):
    sector: str
    role: str
    level: str
    question_count: int = Field(default=5, ge=1, le=20)


class SubmitAnswerRequest(BaseModel):
    session_id: str
    question_index: int
    answer_text: str


class InterviewQuestion(BaseModel):
    id: str
    question_text: str
    question_type: str
    category: str
    difficulty: int
    context: Optional[str] = None
    follow_ups: list[str] = []
    source: str = "database"


class EvaluationResult(BaseModel):
    overall_score: float
    overall_band: str
    scores: list[dict]
    feedback: dict
    suggestions: list[str] = []


# ==============================================================================
# SECTORS & CONFIGURATION
# ==============================================================================

SECTORS_DATA = {
    "technology": {
        "name": "Technology",
        "description": "Software engineering, data science, IT, and tech product roles",
        "formality_level": "moderate",
        "roles": ["software_engineer", "data_scientist", "devops", "product_manager", "qa_engineer"],
        "competencies": ["problem_solving", "technical_skills", "communication", "teamwork", "adaptability"]
    },
    "healthcare": {
        "name": "Healthcare",
        "description": "Medical, nursing, and healthcare administration roles",
        "formality_level": "high",
        "roles": ["registered_nurse", "physician", "medical_assistant", "healthcare_admin", "pharmacist"],
        "competencies": ["patient_care", "clinical_judgment", "communication", "attention_to_detail", "empathy"]
    },
    "finance": {
        "name": "Finance",
        "description": "Banking, investment, accounting, and financial analysis roles",
        "formality_level": "high",
        "roles": ["financial_analyst", "accountant", "investment_banker", "risk_manager", "auditor"],
        "competencies": ["analytical_skills", "attention_to_detail", "quantitative_reasoning", "ethics", "communication"]
    },
    "consulting": {
        "name": "Consulting",
        "description": "Management consulting, strategy, and advisory roles",
        "formality_level": "high",
        "roles": ["consultant", "strategy_analyst", "business_analyst", "project_manager"],
        "competencies": ["problem_solving", "communication", "analytical_skills", "client_management", "presentation"]
    },
    "sales": {
        "name": "Sales",
        "description": "Sales development, account management, and business development roles",
        "formality_level": "moderate",
        "roles": ["sdr", "account_executive", "sales_manager", "business_development"],
        "competencies": ["persuasion", "resilience", "communication", "relationship_building", "goal_orientation"]
    },
    "marketing": {
        "name": "Marketing",
        "description": "Marketing, brand management, and content roles",
        "formality_level": "moderate",
        "roles": ["marketing_manager", "content_strategist", "brand_manager", "digital_marketer"],
        "competencies": ["creativity", "communication", "analytical_skills", "strategic_thinking", "adaptability"]
    },
    "hr": {
        "name": "Human Resources",
        "description": "HR, recruiting, and talent management roles",
        "formality_level": "moderate",
        "roles": ["hr_manager", "recruiter", "talent_acquisition", "hr_business_partner"],
        "competencies": ["communication", "empathy", "conflict_resolution", "organization", "discretion"]
    },
    "legal": {
        "name": "Legal",
        "description": "Legal, compliance, and paralegal roles",
        "formality_level": "very_high",
        "roles": ["attorney", "paralegal", "compliance_officer", "legal_assistant"],
        "competencies": ["analytical_skills", "attention_to_detail", "communication", "research", "ethics"]
    },
    "operations": {
        "name": "Operations",
        "description": "Operations, supply chain, and logistics roles",
        "formality_level": "moderate",
        "roles": ["operations_manager", "supply_chain_analyst", "logistics_coordinator", "process_engineer"],
        "competencies": ["problem_solving", "organization", "analytical_skills", "communication", "efficiency"]
    },
    "education": {
        "name": "Education",
        "description": "Teaching, education administration, and training roles",
        "formality_level": "moderate",
        "roles": ["teacher", "administrator", "curriculum_developer", "trainer"],
        "competencies": ["communication", "patience", "creativity", "organization", "adaptability"]
    }
}

LEVELS_DATA = [
    {"slug": "intern", "name": "Intern", "description": "Entry-level, learning position", "difficulty_min": 1, "difficulty_max": 2},
    {"slug": "junior", "name": "Junior", "description": "Early career, 0-2 years experience", "difficulty_min": 1, "difficulty_max": 3},
    {"slug": "mid", "name": "Mid-Level", "description": "Established professional, 2-5 years", "difficulty_min": 2, "difficulty_max": 4},
    {"slug": "senior", "name": "Senior", "description": "Experienced professional, 5+ years", "difficulty_min": 3, "difficulty_max": 5},
    {"slug": "staff", "name": "Staff", "description": "Senior individual contributor", "difficulty_min": 4, "difficulty_max": 5},
    {"slug": "manager", "name": "Manager", "description": "People management role", "difficulty_min": 3, "difficulty_max": 5},
    {"slug": "director", "name": "Director", "description": "Department leadership", "difficulty_min": 4, "difficulty_max": 5},
]


# ==============================================================================
# ENDPOINTS
# ==============================================================================

@router.get("/sectors", response_model=list[SectorInfo])
async def get_sectors():
    """Get all available sectors with their details."""
    return [
        SectorInfo(
            slug=slug,
            name=data["name"],
            description=data["description"],
            formality_level=data["formality_level"],
            core_competencies=data["competencies"]
        )
        for slug, data in SECTORS_DATA.items()
    ]


@router.get("/sectors/{sector_slug}/roles")
async def get_sector_roles(sector_slug: str):
    """Get roles available for a specific sector."""
    if sector_slug not in SECTORS_DATA:
        raise HTTPException(status_code=404, detail=f"Sector not found: {sector_slug}")

    sector = SECTORS_DATA[sector_slug]
    return {
        "sector": sector_slug,
        "roles": [
            {"slug": role, "name": role.replace("_", " ").title()}
            for role in sector["roles"]
        ]
    }


@router.get("/levels", response_model=list[LevelInfo])
async def get_levels():
    """Get all available experience levels."""
    return [LevelInfo(**level) for level in LEVELS_DATA]


@router.post("/interview/start")
async def start_interview(request: StartInterviewRequest):
    """
    Start a new interview session.

    Returns session ID and first batch of questions.
    """
    # Validate sector and role
    if request.sector not in SECTORS_DATA:
        raise HTTPException(status_code=400, detail=f"Invalid sector: {request.sector}")

    sector_data = SECTORS_DATA[request.sector]
    if request.role not in sector_data["roles"]:
        raise HTTPException(status_code=400, detail=f"Invalid role for sector: {request.role}")

    # Generate session ID
    session_id = str(uuid4())

    # Get questions from database
    pool = await get_pool()
    async with pool.acquire() as conn:
        # Calculate difficulty range based on level
        level_data = next((l for l in LEVELS_DATA if l["slug"] == request.level), LEVELS_DATA[2])
        diff_min = level_data["difficulty_min"]
        diff_max = level_data["difficulty_max"]

        # Query questions - mix of categories
        questions = await conn.fetch("""
            WITH categorized AS (
                SELECT
                    q.id::text,
                    q.question_text,
                    q.question_type,
                    COALESCE(q.question_type, 'general') as category,
                    COALESCE(q.difficulty, 3) as difficulty,
                    q.context,
                    COALESCE(q.follow_up_questions, '[]'::jsonb) as follow_ups,
                    q.source,
                    ROW_NUMBER() OVER (
                        PARTITION BY q.question_type
                        ORDER BY RANDOM()
                    ) as rn
                FROM questions q
                WHERE q.difficulty BETWEEN $1 AND $2
                AND q.is_active = true
            )
            SELECT * FROM categorized
            WHERE rn <= $3
            ORDER BY
                CASE category
                    WHEN 'behavioral' THEN 1
                    WHEN 'technical' THEN 2
                    WHEN 'situational' THEN 3
                    ELSE 4
                END,
                RANDOM()
            LIMIT $4
        """, diff_min, diff_max, request.question_count // 4 + 1, request.question_count)

        interview_questions = []
        for q in questions:
            follow_ups = q['follow_ups'] if isinstance(q['follow_ups'], list) else []
            interview_questions.append(InterviewQuestion(
                id=q['id'],
                question_text=q['question_text'],
                question_type=q['question_type'] or 'general',
                category=q['category'] or 'general',
                difficulty=q['difficulty'],
                context=q['context'],
                follow_ups=follow_ups[:3] if follow_ups else [],
                source="database"
            ))

        # If we don't have enough questions, add some defaults
        if len(interview_questions) < request.question_count:
            default_questions = [
                InterviewQuestion(
                    id=str(uuid4()),
                    question_text="Tell me about yourself and your background.",
                    question_type="general",
                    category="general",
                    difficulty=1,
                    context="Opening question to understand candidate's background",
                    follow_ups=["What drew you to this field?", "What are you most proud of?"],
                    source="default"
                ),
                InterviewQuestion(
                    id=str(uuid4()),
                    question_text="Describe a challenging situation you faced at work and how you handled it.",
                    question_type="behavioral",
                    category="behavioral",
                    difficulty=3,
                    context="STAR format expected",
                    follow_ups=["What would you do differently?", "What did you learn?"],
                    source="default"
                ),
                InterviewQuestion(
                    id=str(uuid4()),
                    question_text=f"What interests you about this {request.role.replace('_', ' ')} position?",
                    question_type="general",
                    category="general",
                    difficulty=2,
                    context="Assess motivation and fit",
                    follow_ups=["How does this align with your career goals?"],
                    source="default"
                ),
                InterviewQuestion(
                    id=str(uuid4()),
                    question_text="How do you prioritize competing tasks when you have multiple deadlines?",
                    question_type="situational",
                    category="situational",
                    difficulty=3,
                    context="Assess organizational skills",
                    follow_ups=["Give me an example of when this happened."],
                    source="default"
                ),
                InterviewQuestion(
                    id=str(uuid4()),
                    question_text="Where do you see yourself in 5 years?",
                    question_type="general",
                    category="general",
                    difficulty=2,
                    context="Career planning and ambition",
                    follow_ups=["How does this role fit into that plan?"],
                    source="default"
                ),
            ]

            while len(interview_questions) < request.question_count and default_questions:
                interview_questions.append(default_questions.pop(0))

    return {
        "success": True,
        "session_id": session_id,
        "sector": request.sector,
        "role": request.role,
        "level": request.level,
        "total_questions": len(interview_questions),
        "questions": [q.model_dump() for q in interview_questions],
        "competencies": sector_data["competencies"]
    }


@router.post("/interview/evaluate")
async def evaluate_answer(request: SubmitAnswerRequest):
    """
    Evaluate a candidate's answer to a question using the enhanced scoring engine.

    Uses multi-layer evaluation:
    - STAR analysis for behavioral questions
    - Competency detection
    - Sector-specific signals
    - Dimension scoring with evidence
    """
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'agent'))

    try:
        from enhanced_scorer import EnhancedScoringEngine
    except ImportError:
        # Fallback to basic scoring if enhanced scorer not available
        return await _basic_evaluate(request)

    answer = request.answer_text.strip()
    if not answer:
        return {
            "success": False,
            "error": "Empty response"
        }

    # Get session context (mock for now - in production would retrieve from DB)
    # For prototype, we'll use sensible defaults
    sector_slug = "technology"
    role_slug = "software_engineer"
    level_slug = "mid"
    question_category = "behavioral"  # Default to behavioral
    expected_competencies = ["problem_solving", "communication", "leadership"]

    # Use enhanced scoring engine
    engine = EnhancedScoringEngine(use_llm=False)

    try:
        result = await engine.evaluate(
            question_text="Interview question",  # Would come from session
            response_text=answer,
            question_category=question_category,
            sector_slug=sector_slug,
            role_slug=role_slug,
            level_slug=level_slug,
            expected_competencies=expected_competencies
        )

        # Convert to frontend-friendly format
        dimension_scores = [
            {
                "dimension": dim.dimension_slug,
                "score": int(round(dim.score)),
                "feedback": dim.evidence[0] if dim.evidence else f"Score: {dim.score}/5"
            }
            for dim in result.dimension_scores
        ]

        # STAR elements for behavioral
        star_elements = {}
        if result.star_analysis:
            star_elements = {
                "situation": result.star_analysis.situation_detected,
                "task": result.star_analysis.task_detected,
                "action": result.star_analysis.action_detected,
                "result": result.star_analysis.result_detected
            }

        # Competencies detected
        competencies_detected = [
            {
                "name": comp.competency_name,
                "score": comp.score,
                "detected": comp.detected
            }
            for comp in result.competency_scores if comp.detected
        ]

        return {
            "success": True,
            "session_id": request.session_id,
            "question_index": request.question_index,
            "evaluation": {
                "overall_score": result.overall_score,
                "overall_band": result.overall_band,
                "confidence": result.confidence,
                "scores": dimension_scores,
                "feedback": {
                    "strengths": result.strengths,
                    "improvements": result.improvements
                },
                "coaching_tips": result.coaching_tips,
                "word_count": len(answer.split()),
                "star_elements_found": star_elements,
                "star_completeness": result.star_analysis.star_completeness if result.star_analysis else 0,
                "metrics_found": result.star_analysis.metrics_found if result.star_analysis else [],
                "competencies_detected": competencies_detected,
                "role_fit_score": result.role_fit_score,
                "level_appropriateness": result.level_appropriateness
            }
        }

    except Exception as e:
        # Log error and fall back to basic scoring
        print(f"[ERROR] Enhanced scoring failed: {e}")
        return await _basic_evaluate(request)
    finally:
        await engine.close()


async def _basic_evaluate(request: SubmitAnswerRequest):
    """Fallback basic evaluation when enhanced scorer is unavailable"""
    answer = request.answer_text.strip()
    word_count = len(answer.split())

    # Basic scoring heuristics
    if word_count < 20:
        length_score = 2
        length_feedback = "Response is too brief. Aim for more detailed answers."
    elif word_count < 50:
        length_score = 3
        length_feedback = "Response length is acceptable but could be more detailed."
    elif word_count < 150:
        length_score = 4
        length_feedback = "Good response length with adequate detail."
    else:
        length_score = 5
        length_feedback = "Excellent depth and detail in response."

    # Check for STAR elements
    answer_lower = answer.lower()
    star_keywords = {
        "situation": ["situation", "context", "background", "when", "while"],
        "task": ["task", "responsible", "role", "goal", "objective"],
        "action": ["action", "i did", "i took", "i decided", "i implemented", "i led"],
        "result": ["result", "outcome", "achieved", "improved", "reduced", "increased"]
    }

    star_scores = {}
    for component, keywords in star_keywords.items():
        star_scores[component] = any(kw in answer_lower for kw in keywords)

    star_count = sum(star_scores.values())
    structure_score = min(5, 2 + star_count)

    # Examples and communication
    example_indicators = ["for example", "specifically", "one time", "instance", "$", "%", "team of", "led"]
    has_examples = any(ind in answer_lower for ind in example_indicators)
    example_score = 4 if has_examples else 3

    transitions = ["first", "then", "next", "finally", "however", "additionally", "moreover", "as a result"]
    transition_count = sum(1 for t in transitions if t in answer_lower)
    communication_score = min(5, 3 + transition_count)

    dimension_scores = [
        {"dimension": "communication", "score": communication_score,
         "feedback": "Clear and articulate response." if communication_score >= 4 else "Could improve clarity and flow."},
        {"dimension": "relevance", "score": 4,
         "feedback": "Response addresses the question."},
        {"dimension": "depth", "score": length_score,
         "feedback": length_feedback},
        {"dimension": "examples", "score": example_score,
         "feedback": "Good use of specific examples." if has_examples else "Adding specific examples would strengthen the response."},
        {"dimension": "structure", "score": structure_score,
         "feedback": f"STAR elements present: {star_count}/4" if star_count > 0 else "Consider using STAR format."}
    ]

    overall_score = sum(d["score"] for d in dimension_scores) / len(dimension_scores)

    if overall_score >= 4.5:
        band = "Exceptional"
    elif overall_score >= 3.5:
        band = "Strong"
    elif overall_score >= 2.5:
        band = "Developing"
    else:
        band = "Needs Improvement"

    strengths = []
    improvements = []

    if length_score >= 4:
        strengths.append("Provided detailed and thorough response")
    else:
        improvements.append("Expand your answers with more detail and context")

    if has_examples:
        strengths.append("Included specific examples to illustrate points")
    else:
        improvements.append("Add concrete examples to support your points")

    if star_count >= 3:
        strengths.append("Well-structured response following STAR format")
    elif star_count > 0:
        improvements.append("Complete all STAR elements (Situation, Task, Action, Result)")
    else:
        improvements.append("Structure answers using STAR format for behavioral questions")

    if communication_score >= 4:
        strengths.append("Clear communication with good flow")

    return {
        "success": True,
        "session_id": request.session_id,
        "question_index": request.question_index,
        "evaluation": {
            "overall_score": round(overall_score, 1),
            "overall_band": band,
            "scores": dimension_scores,
            "feedback": {
                "strengths": strengths,
                "improvements": improvements
            },
            "word_count": word_count,
            "star_elements_found": star_scores
        }
    }


@router.get("/interview/{session_id}/summary")
async def get_interview_summary(session_id: str):
    """
    Get summary of completed interview.

    For prototype, returns mock summary data.
    """
    return {
        "success": True,
        "session_id": session_id,
        "summary": {
            "total_questions": 5,
            "questions_answered": 5,
            "average_score": 3.8,
            "overall_assessment": "Strong",
            "top_strengths": [
                "Clear communication skills",
                "Good use of specific examples",
                "Demonstrated relevant experience"
            ],
            "areas_to_improve": [
                "Practice STAR format for behavioral questions",
                "Provide more quantifiable results",
                "Prepare more concise opening statements"
            ],
            "recommended_focus": [
                "Practice common behavioral questions",
                "Prepare 5-7 STAR stories",
                "Research the company thoroughly"
            ]
        }
    }
