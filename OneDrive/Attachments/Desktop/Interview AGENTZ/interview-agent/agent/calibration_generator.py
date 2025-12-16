"""
Calibration Example Generator for LLM Training

This module generates calibration examples (Q&A pairs with expert scores)
for training the LLM evaluation system. It creates diverse examples across
score levels (1-5) for different sectors, roles, and levels.

The generated examples go through a human review workflow before being used
as ground truth for few-shot calibration.
"""

import asyncio
import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class CalibrationType(str, Enum):
    ANCHOR_1 = "anchor_1"       # Clear failure example (score ~1)
    ANCHOR_2 = "anchor_2"       # Below expectations (score ~2)
    ANCHOR_3 = "anchor_3"       # Meets bar (score ~3)
    ANCHOR_4 = "anchor_4"       # Strong (score ~4)
    ANCHOR_5 = "anchor_5"       # Exceptional (score ~5)
    EDGE_CASE = "edge_case"     # Borderline/tricky case
    RED_FLAG = "red_flag"       # Contains specific red flags to detect
    SECTOR_SPECIFIC = "sector_specific"  # Tests sector-specific signals


@dataclass
class DimensionExpertScore:
    """Expert score for a single dimension."""
    dimension_slug: str
    score: int  # 1-5
    evidence: str  # Exact quote from response
    reasoning: str  # Why this score


@dataclass
class CalibrationExample:
    """A calibration example with expert-scored Q&A pair."""
    id: str
    question_text: str
    question_category: str  # behavioral, technical, situational, general
    response_text: str

    # Context
    sector_slug: str
    role_slug: str
    level_slug: str

    # Expert scores (ground truth)
    expert_overall_score: float
    expert_dimension_scores: list[DimensionExpertScore]

    # Metadata
    calibration_type: CalibrationType
    expert_notes: str
    why_this_score: str  # Explanation for training

    # Generation tracking
    generated_by: str = "llm"  # 'llm' or 'human'
    generation_prompt: str = ""
    is_verified: bool = False
    quality_score: Optional[float] = None

    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary for database insertion."""
        return {
            "id": self.id,
            "question_text": self.question_text,
            "question_category": self.question_category,
            "response_text": self.response_text,
            "sector_slug": self.sector_slug,
            "role_slug": self.role_slug,
            "level_slug": self.level_slug,
            "expert_overall_score": self.expert_overall_score,
            "expert_dimension_scores": json.dumps([
                {
                    "dimension_slug": d.dimension_slug,
                    "score": d.score,
                    "evidence": d.evidence,
                    "reasoning": d.reasoning
                }
                for d in self.expert_dimension_scores
            ]),
            "calibration_type": self.calibration_type.value,
            "expert_notes": self.expert_notes,
            "why_this_score": self.why_this_score,
            "generated_by": self.generated_by,
            "generation_prompt": self.generation_prompt,
            "is_verified": self.is_verified,
            "quality_score": self.quality_score,
            "created_at": self.created_at.isoformat(),
        }


# Scoring dimensions to evaluate
SCORING_DIMENSIONS = [
    {"slug": "relevance", "name": "Relevance", "weight": 1.0},
    {"slug": "structure", "name": "Structure & Clarity", "weight": 1.0},
    {"slug": "depth", "name": "Depth for Level", "weight": 1.2},
    {"slug": "examples", "name": "Examples & Evidence", "weight": 1.1},
    {"slug": "communication", "name": "Communication", "weight": 0.9},
]


# Role-specific guidance for generating realistic responses
ROLE_RESPONSE_GUIDANCE = {
    "medical_assistant": {
        "terminology": ["vitals", "rooming", "EMR", "SBAR", "provider", "patient intake", "chief complaint", "BP", "pulse", "temperature"],
        "scenarios": ["busy clinic", "elevated vitals", "patient distress", "documentation", "multiple patients"],
        "level_expectations": {
            "junior": "follows protocols, asks questions, supervised tasks",
            "mid": "independent clinical judgment, recognizes abnormals, escalates appropriately",
            "senior": "trains others, optimizes workflow, handles complex situations",
        }
    },
    "registered_nurse": {
        "terminology": ["assessment", "nursing process", "ADPIE", "medication administration", "five rights", "code response", "patient advocacy", "discharge planning"],
        "scenarios": ["deteriorating patient", "medication error prevention", "family communication", "interdisciplinary rounds", "emergency response"],
        "level_expectations": {
            "junior": "systematic assessment, follows protocols, seeks guidance",
            "mid": "clinical reasoning, initiates interventions, coordinates care",
            "senior": "charge nurse duties, precepting, handles emergencies independently",
        }
    },
    "software_engineer": {
        "terminology": ["architecture", "scalability", "microservices", "CI/CD", "code review", "technical debt", "system design", "APIs"],
        "scenarios": ["production incident", "technical disagreement", "legacy migration", "performance optimization", "cross-team collaboration"],
        "level_expectations": {
            "junior": "implements features, learns patterns, code quality",
            "mid": "owns components, mentors juniors, technical decisions",
            "senior": "system design, cross-team influence, technical strategy",
        }
    },
    "product_manager": {
        "terminology": ["roadmap", "prioritization", "stakeholders", "user research", "metrics", "MVP", "product strategy", "sprint planning"],
        "scenarios": ["competing priorities", "stakeholder alignment", "feature trade-offs", "launch decisions", "user feedback"],
        "level_expectations": {
            "junior": "executes roadmap, gathers requirements, user interviews",
            "mid": "owns product area, makes prioritization calls, cross-functional leadership",
            "senior": "product strategy, org influence, complex stakeholder management",
        }
    },
    "sdr": {
        "terminology": ["prospecting", "cold call", "objection handling", "pipeline", "qualification", "discovery", "CRM", "quota"],
        "scenarios": ["rejection handling", "gatekeeper navigation", "competitive objection", "time management", "goal achievement"],
        "level_expectations": {
            "junior": "learns scripts, high activity, builds confidence",
            "mid": "adapts approach, mentors, consistent quota attainment",
            "senior": "team leadership, process improvement, complex accounts",
        }
    },
    "financial_analyst": {
        "terminology": ["DCF", "valuation", "financial modeling", "variance analysis", "forecasting", "due diligence", "P&L", "EBITDA"],
        "scenarios": ["tight deadline analysis", "conflicting data", "stakeholder presentation", "model error discovery", "M&A support"],
        "level_expectations": {
            "junior": "builds models, data gathering, supports senior analysts",
            "mid": "owns analyses, presents to leadership, model design",
            "senior": "strategic advisory, complex valuations, team development",
        }
    },
}


# Score-level descriptions for generation
SCORE_LEVEL_DESCRIPTIONS = {
    1: {
        "label": "Poor / Clear Failure",
        "description": "Response completely misses the mark. May be off-topic, show dangerous lack of knowledge, or demonstrate disqualifying red flags.",
        "characteristics": [
            "Does not address the question",
            "Vague or generic with no specifics",
            "Shows lack of basic role knowledge",
            "Contains red flags (safety issues, integrity concerns)",
            "No examples or evidence",
            "Rambling, incoherent structure",
        ]
    },
    2: {
        "label": "Below Expectations / Developing",
        "description": "Response shows some awareness but falls short of expectations for the level. Missing key elements or depth.",
        "characteristics": [
            "Partially addresses question",
            "Limited specific examples",
            "Surface-level understanding",
            "Missing important considerations",
            "Weak structure",
            "Appropriate for lower level but not current",
        ]
    },
    3: {
        "label": "Meets Bar / Acceptable",
        "description": "Solid response that meets expectations. Demonstrates competence but without standout elements.",
        "characteristics": [
            "Directly answers the question",
            "Provides relevant examples",
            "Shows appropriate knowledge for level",
            "Clear structure (STAR or equivalent)",
            "Professional communication",
            "Expected depth for role/level",
        ]
    },
    4: {
        "label": "Strong / Above Expectations",
        "description": "Response exceeds expectations. Shows depth, insight, and strong competency demonstration.",
        "characteristics": [
            "Comprehensive answer with nuance",
            "Multiple strong examples",
            "Shows deeper understanding",
            "Demonstrates impact and results",
            "Excellent structure and clarity",
            "Proactive considerations",
        ]
    },
    5: {
        "label": "Exceptional / Outstanding",
        "description": "Best-in-class response. Demonstrates mastery and would impress even senior interviewers.",
        "characteristics": [
            "Exceptional depth and insight",
            "Compelling examples with measurable impact",
            "Shows strategic thinking",
            "Demonstrates leadership or influence",
            "Perfect structure and communication",
            "Goes beyond the question appropriately",
        ]
    },
}


CALIBRATION_GENERATION_PROMPT = """# Generate Calibration Example for Interview Evaluation Training

You are creating a calibration example for training an LLM to score interview responses consistently.

## Target Score Level: {target_score} - {score_label}
{score_description}

Characteristics of this score level:
{score_characteristics}

## Context
- **Sector**: {sector} ({sector_description})
- **Role**: {role}
- **Level**: {level}
- **Question Category**: {question_category}

## Role-Specific Guidance
**Terminology to use**: {role_terminology}
**Realistic scenarios**: {role_scenarios}
**Level expectations**: {level_expectations}

## Your Task

Generate a realistic interview question and candidate response that exemplifies a **Score {target_score}** response.

### Requirements:
1. **Question**: Create a role-appropriate {question_category} question
2. **Response**: Write a candidate response that clearly demonstrates score level {target_score}
3. **Scoring**: Provide expert scores for each dimension with evidence and reasoning

### Dimension Scoring Guide:
{dimension_guide}

## Output Format
Respond with valid JSON:
```json
{{
    "question_text": "The interview question",
    "response_text": "The candidate's response (100-300 words for behavioral/situational, may be shorter for technical)",
    "expert_overall_score": {target_score}.0,
    "expert_dimension_scores": [
        {{
            "dimension_slug": "relevance",
            "score": 4,
            "evidence": "Exact quote from the response",
            "reasoning": "Why this score for this dimension"
        }}
    ],
    "expert_notes": "Brief notes about why this is a good calibration example",
    "why_this_score": "Clear explanation of why this response earns score {target_score}"
}}
```

## Critical Rules:
- Response should be realistic for the role/level, not artificial
- Evidence must be EXACT quotes from your response_text
- Scores should be consistent with target level (±0.5 variance allowed for dimensions)
- Include role-specific terminology naturally
- For lower scores (1-2), include common mistakes candidates make
- For higher scores (4-5), show what excellence looks like for this specific role"""


SECTOR_DESCRIPTIONS = {
    "healthcare": "Patient care, medical procedures, HIPAA compliance, safety protocols",
    "technology": "Software development, system design, technical problem-solving",
    "finance": "Financial analysis, modeling, risk assessment, regulatory compliance",
    "sales": "Business development, relationship building, quota achievement",
    "consulting": "Client engagement, problem structuring, strategic recommendations",
    "legal": "Legal analysis, client counseling, regulatory compliance",
    "hr": "Talent management, employee relations, organizational development",
    "marketing": "Brand strategy, campaign management, analytics",
    "operations": "Process optimization, supply chain, efficiency improvement",
}


class CalibrationGenerator:
    """
    Generates calibration examples for LLM training using GPT-4.

    Each example includes:
    - A realistic interview question for the context
    - A candidate response calibrated to a specific score level
    - Expert scores with evidence and reasoning
    """

    def __init__(
        self,
        model: str = "gpt-4o",
        temperature: float = 0.7,
    ):
        self.model = model
        self.temperature = temperature
        self._client = None

    def _get_client(self):
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            try:
                from openai import OpenAI
                api_key = os.environ.get("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError("OPENAI_API_KEY environment variable not set")
                self._client = OpenAI(api_key=api_key)
            except ImportError:
                raise ImportError("openai package required: pip install openai")
        return self._client

    async def generate_calibration_example(
        self,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
        target_score: int,
    ) -> CalibrationExample:
        """
        Generate a single calibration example for the given context and score level.

        Args:
            sector_slug: Industry sector (healthcare, technology, etc.)
            role_slug: Job role (medical_assistant, software_engineer, etc.)
            level_slug: Experience level (junior, mid, senior)
            question_category: Question type (behavioral, technical, situational, general)
            target_score: Target score level (1-5)

        Returns:
            CalibrationExample ready for human review
        """
        prompt = self._build_generation_prompt(
            sector_slug, role_slug, level_slug, question_category, target_score
        )

        try:
            response_data = await self._call_llm(prompt)

            # Parse dimension scores
            dimension_scores = [
                DimensionExpertScore(
                    dimension_slug=d["dimension_slug"],
                    score=int(d["score"]),
                    evidence=d["evidence"],
                    reasoning=d["reasoning"],
                )
                for d in response_data.get("expert_dimension_scores", [])
            ]

            # Determine calibration type based on target score
            calibration_type = CalibrationType(f"anchor_{target_score}")

            return CalibrationExample(
                id=str(uuid.uuid4()),
                question_text=response_data["question_text"],
                question_category=question_category,
                response_text=response_data["response_text"],
                sector_slug=sector_slug,
                role_slug=role_slug,
                level_slug=level_slug,
                expert_overall_score=float(response_data.get("expert_overall_score", target_score)),
                expert_dimension_scores=dimension_scores,
                calibration_type=calibration_type,
                expert_notes=response_data.get("expert_notes", ""),
                why_this_score=response_data.get("why_this_score", ""),
                generated_by="llm",
                generation_prompt=prompt,
                is_verified=False,
            )

        except Exception as e:
            raise RuntimeError(f"Failed to generate calibration example: {e}")

    def _build_generation_prompt(
        self,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        question_category: str,
        target_score: int,
    ) -> str:
        """Build the prompt for generating a calibration example."""

        score_info = SCORE_LEVEL_DESCRIPTIONS[target_score]
        role_info = ROLE_RESPONSE_GUIDANCE.get(role_slug, {
            "terminology": ["industry terms", "role-specific language"],
            "scenarios": ["common workplace situations"],
            "level_expectations": {level_slug: "appropriate for level"}
        })

        # Build dimension guide
        dimension_guide = "\n".join([
            f"- **{d['name']}** (weight: {d['weight']}): Score based on {d['slug']} criteria"
            for d in SCORING_DIMENSIONS
        ])

        return CALIBRATION_GENERATION_PROMPT.format(
            target_score=target_score,
            score_label=score_info["label"],
            score_description=score_info["description"],
            score_characteristics="\n".join(f"- {c}" for c in score_info["characteristics"]),
            sector=sector_slug,
            sector_description=SECTOR_DESCRIPTIONS.get(sector_slug, "industry sector"),
            role=role_slug,
            level=level_slug,
            question_category=question_category,
            role_terminology=", ".join(role_info.get("terminology", [])),
            role_scenarios=", ".join(role_info.get("scenarios", [])),
            level_expectations=role_info.get("level_expectations", {}).get(level_slug, "appropriate for level"),
            dimension_guide=dimension_guide,
        )

    async def _call_llm(self, prompt: str) -> dict:
        """Call the LLM and return parsed JSON response."""
        client = self._get_client()

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert interviewer creating calibration examples for training an evaluation system. Respond only with valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
                max_tokens=2500,
                response_format={"type": "json_object"},
            ),
        )

        raw_response = response.choices[0].message.content
        return json.loads(raw_response)

    async def generate_calibration_set(
        self,
        sector_slug: str,
        role_slug: str,
        level_slug: str,
        questions_per_score: int = 2,
    ) -> list[CalibrationExample]:
        """
        Generate a complete calibration set for a role/level combination.

        Creates examples for each score level (1-5) and question category.

        Args:
            sector_slug: Industry sector
            role_slug: Job role
            level_slug: Experience level
            questions_per_score: Number of examples per score level per category

        Returns:
            List of CalibrationExample objects
        """
        examples = []
        categories = ["behavioral", "technical", "situational"]

        for category in categories:
            for score in range(1, 6):
                for _ in range(questions_per_score):
                    try:
                        example = await self.generate_calibration_example(
                            sector_slug=sector_slug,
                            role_slug=role_slug,
                            level_slug=level_slug,
                            question_category=category,
                            target_score=score,
                        )
                        examples.append(example)
                        print(f"  Generated {category} score {score} example for {role_slug}/{level_slug}")
                    except Exception as e:
                        print(f"  Error generating {category} score {score}: {e}")
                        continue

        return examples


class CalibrationDatabaseInserter:
    """Inserts calibration examples into the database."""

    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string or os.environ.get("DATABASE_URL")
        self._pool = None

    async def _get_pool(self):
        """Get or create connection pool."""
        if self._pool is None:
            try:
                import asyncpg
                self._pool = await asyncpg.create_pool(self.connection_string)
            except ImportError:
                raise ImportError("asyncpg package required: pip install asyncpg")
        return self._pool

    async def insert_example(self, example: CalibrationExample) -> str:
        """Insert a single calibration example into the database."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            result = await conn.fetchrow("""
                INSERT INTO calibration_examples (
                    id, question_text, question_category, response_text,
                    sector_slug, role_slug, level_slug,
                    expert_overall_score, expert_dimension_scores,
                    calibration_type, expert_notes, why_this_score,
                    generated_by, generation_prompt, is_verified
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15
                )
                ON CONFLICT (id) DO NOTHING
                RETURNING id
            """,
                example.id,
                example.question_text,
                example.question_category,
                example.response_text,
                example.sector_slug,
                example.role_slug,
                example.level_slug,
                example.expert_overall_score,
                json.dumps([
                    {
                        "dimension_slug": d.dimension_slug,
                        "score": d.score,
                        "evidence": d.evidence,
                        "reasoning": d.reasoning,
                    }
                    for d in example.expert_dimension_scores
                ]),
                example.calibration_type.value,
                example.expert_notes,
                example.why_this_score,
                example.generated_by,
                example.generation_prompt,
                example.is_verified,
            )

            return result["id"] if result else None

    async def insert_examples(self, examples: list[CalibrationExample]) -> int:
        """Insert multiple calibration examples. Returns count of inserted."""
        inserted = 0
        for example in examples:
            result = await self.insert_example(example)
            if result:
                inserted += 1
        return inserted

    async def add_to_review_queue(self, example_id: str, priority: int = 5) -> str:
        """Add a calibration example to the human review queue."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            result = await conn.fetchrow("""
                INSERT INTO calibration_review_queue (
                    example_id, status, priority
                ) VALUES ($1, 'pending', $2)
                ON CONFLICT (example_id) DO NOTHING
                RETURNING id
            """, example_id, priority)

            return result["id"] if result else None

    async def close(self):
        """Close the connection pool."""
        if self._pool:
            await self._pool.close()


async def generate_healthcare_calibration(
    generator: CalibrationGenerator,
    inserter: CalibrationDatabaseInserter = None,
) -> list[CalibrationExample]:
    """Generate calibration examples for healthcare roles."""

    examples = []

    healthcare_configs = [
        ("healthcare", "medical_assistant", "junior"),
        ("healthcare", "medical_assistant", "mid"),
        ("healthcare", "medical_assistant", "senior"),
        ("healthcare", "registered_nurse", "junior"),
        ("healthcare", "registered_nurse", "mid"),
        ("healthcare", "registered_nurse", "senior"),
    ]

    for sector, role, level in healthcare_configs:
        print(f"\nGenerating calibration for {role}/{level}...")
        role_examples = await generator.generate_calibration_set(
            sector_slug=sector,
            role_slug=role,
            level_slug=level,
            questions_per_score=2,  # 2 per score × 5 scores × 3 categories = 30 per role/level
        )
        examples.extend(role_examples)

        if inserter:
            inserted = await inserter.insert_examples(role_examples)
            print(f"  Inserted {inserted} examples to database")
            # Add to review queue
            for ex in role_examples:
                await inserter.add_to_review_queue(ex.id)

    return examples


async def generate_technology_calibration(
    generator: CalibrationGenerator,
    inserter: CalibrationDatabaseInserter = None,
) -> list[CalibrationExample]:
    """Generate calibration examples for technology roles."""

    examples = []

    tech_configs = [
        ("technology", "software_engineer", "junior"),
        ("technology", "software_engineer", "mid"),
        ("technology", "software_engineer", "senior"),
        ("technology", "product_manager", "mid"),
        ("technology", "product_manager", "senior"),
    ]

    for sector, role, level in tech_configs:
        print(f"\nGenerating calibration for {role}/{level}...")
        role_examples = await generator.generate_calibration_set(
            sector_slug=sector,
            role_slug=role,
            level_slug=level,
            questions_per_score=2,
        )
        examples.extend(role_examples)

        if inserter:
            inserted = await inserter.insert_examples(role_examples)
            print(f"  Inserted {inserted} examples to database")
            for ex in role_examples:
                await inserter.add_to_review_queue(ex.id)

    return examples


if __name__ == "__main__":
    async def main():
        print("=== Calibration Example Generator ===\n")

        generator = CalibrationGenerator(model="gpt-4o")

        # Generate a single example to test
        print("Generating test example...")
        example = await generator.generate_calibration_example(
            sector_slug="healthcare",
            role_slug="medical_assistant",
            level_slug="mid",
            question_category="situational",
            target_score=4,
        )

        print(f"\n=== Generated Example ===")
        print(f"Question: {example.question_text}")
        print(f"\nResponse ({len(example.response_text)} chars):")
        print(example.response_text[:500] + "..." if len(example.response_text) > 500 else example.response_text)
        print(f"\nOverall Score: {example.expert_overall_score}")
        print(f"Why This Score: {example.why_this_score}")
        print(f"\nDimension Scores:")
        for dim in example.expert_dimension_scores:
            print(f"  {dim.dimension_slug}: {dim.score}/5")
            print(f"    Evidence: {dim.evidence[:100]}...")
            print(f"    Reasoning: {dim.reasoning}")

        print(f"\nCalibration Type: {example.calibration_type}")
        print(f"Expert Notes: {example.expert_notes}")

    asyncio.run(main())
