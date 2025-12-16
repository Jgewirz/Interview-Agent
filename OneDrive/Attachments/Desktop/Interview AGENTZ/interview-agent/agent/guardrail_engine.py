"""
LLM Guardrail Engine for Interview Generation and Evaluation

This module enforces sector-specific and role-specific rules to ensure:
1. Interviews are crafted appropriately for the user's chosen sector and position
2. Grading follows sector and role-specific criteria
3. All guardrail violations are logged for audit

The guardrail system operates at two levels:
- INTERVIEW GENERATION: Ensures correct question mix, competencies, and structure
- EVALUATION/SCORING: Ensures appropriate scoring criteria and signals are applied
"""

import os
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
# ENUMS AND TYPES
# ============================================================================

class GuardrailSeverity(Enum):
    ERROR = "error"      # Blocks operation
    WARNING = "warning"  # Allows but logs
    INFO = "info"        # Informational only


class InterviewGuardrailType(Enum):
    REQUIRED_CATEGORY = "required_category"
    REQUIRED_COMPETENCY = "required_competency"
    REQUIRED_TOPIC = "required_topic"
    FORBIDDEN_TOPIC = "forbidden_topic"
    DIFFICULTY_RANGE = "difficulty_range"
    CATEGORY_CAP = "category_cap"
    MINIMUM_QUESTIONS = "minimum_questions"
    REQUIRED_FOLLOWUP = "required_followup"
    TIME_ALLOCATION = "time_allocation"
    SEQUENCE_RULE = "sequence_rule"


class EvaluationGuardrailType(Enum):
    REQUIRED_DIMENSION = "required_dimension"
    DIMENSION_WEIGHT = "dimension_weight"
    MINIMUM_EVIDENCE = "minimum_evidence"
    REQUIRED_SIGNAL = "required_signal"
    SCORING_THRESHOLD = "scoring_threshold"
    RED_FLAG_MANDATORY = "red_flag_mandatory"
    COMPETENCY_MAPPING = "competency_mapping"
    RESPONSE_LENGTH = "response_length"
    SECTOR_TERMINOLOGY = "sector_terminology"


@dataclass
class GuardrailViolation:
    """Represents a guardrail violation"""
    guardrail_id: str
    rule_type: str
    rule_name: str
    severity: GuardrailSeverity
    violation_message: str
    details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "guardrail_id": self.guardrail_id,
            "rule_type": self.rule_type,
            "rule_name": self.rule_name,
            "severity": self.severity.value,
            "violation_message": self.violation_message,
            "details": self.details
        }


@dataclass
class GuardrailResult:
    """Result of guardrail validation"""
    passed: bool
    violations: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    applied_rules: list = field(default_factory=list)

    def has_errors(self) -> bool:
        return any(v.severity == GuardrailSeverity.ERROR for v in self.violations)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "violations": [v.to_dict() for v in self.violations],
            "warnings": [w.to_dict() for w in self.warnings],
            "applied_rules": self.applied_rules,
            "error_count": len([v for v in self.violations if v.severity == GuardrailSeverity.ERROR]),
            "warning_count": len([v for v in self.violations if v.severity == GuardrailSeverity.WARNING])
        }


@dataclass
class SectorContext:
    """Sector-specific context for interviews"""
    slug: str
    name: str
    formality_level: str
    communication_style: str
    decision_speed: str
    primary_competencies: list
    critical_knowledge_areas: list


@dataclass
class InterviewContext:
    """Full context for interview generation"""
    sector_slug: Optional[str]
    role_slug: str
    level_slug: str
    company_style: Optional[str] = None
    question_count: int = 12
    focus_tags: list = field(default_factory=list)


@dataclass
class EvaluationContext:
    """Full context for evaluation"""
    sector_slug: Optional[str]
    role_slug: str
    level_slug: str
    question_category: str
    question_id: str
    question_text: str
    response_text: str


# ============================================================================
# GUARDRAIL ENGINE
# ============================================================================

class GuardrailEngine:
    """
    Main guardrail engine that enforces sector and role-specific rules
    for interview generation and evaluation.
    """

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None
        self._interview_guardrails_cache = {}
        self._evaluation_guardrails_cache = {}
        self._sector_cache = {}
        self._competency_requirements_cache = {}

    async def connect(self):
        """Create database connection pool"""
        if not self.pool:
            self.pool = await asyncpg.create_pool(self.database_url)

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()
            self.pool = None

    # ========================================================================
    # SECTOR CONTEXT
    # ========================================================================

    async def get_sector_context(self, sector_slug: str) -> Optional[SectorContext]:
        """Get sector-specific context and characteristics"""
        if sector_slug in self._sector_cache:
            return self._sector_cache[sector_slug]

        await self.connect()
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT slug, name, formality_level, communication_style,
                       decision_speed, primary_competencies, critical_knowledge_areas
                FROM sectors
                WHERE slug = $1 AND is_active = true
            """, sector_slug)

            if row:
                context = SectorContext(
                    slug=row['slug'],
                    name=row['name'],
                    formality_level=row['formality_level'],
                    communication_style=row['communication_style'],
                    decision_speed=row['decision_speed'],
                    primary_competencies=row['primary_competencies'] or [],
                    critical_knowledge_areas=row['critical_knowledge_areas'] or []
                )
                self._sector_cache[sector_slug] = context
                return context

        return None

    async def get_all_sectors(self) -> list:
        """Get all available sectors"""
        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT slug, name, description
                FROM sectors
                WHERE is_active = true
                ORDER BY display_order, name
            """)
            return [dict(row) for row in rows]

    # ========================================================================
    # INTERVIEW GENERATION GUARDRAILS
    # ========================================================================

    async def get_interview_guardrails(
        self,
        context: InterviewContext
    ) -> list:
        """
        Get all applicable interview guardrails for the given context.
        Guardrails are fetched in priority order and include:
        - Universal rules (NULL sector/role/level)
        - Sector-specific rules
        - Role-specific rules
        - Level-specific rules
        - Combination rules (sector+role, role+level, etc.)
        """
        cache_key = f"{context.sector_slug}:{context.role_slug}:{context.level_slug}"
        if cache_key in self._interview_guardrails_cache:
            return self._interview_guardrails_cache[cache_key]

        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, sector_slug, role_slug, level_slug, rule_type,
                       rule_config, rule_name, rule_description,
                       violation_message, severity, priority
                FROM interview_guardrails
                WHERE is_active = true
                  AND (sector_slug IS NULL OR sector_slug = $1)
                  AND (role_slug IS NULL OR role_slug = $2)
                  AND (level_slug IS NULL OR level_slug = $3)
                ORDER BY priority ASC, rule_name ASC
            """, context.sector_slug, context.role_slug, context.level_slug)

            guardrails = []
            for row in rows:
                g = dict(row)
                # Parse JSONB rule_config if it's a string
                if isinstance(g.get('rule_config'), str):
                    g['rule_config'] = json.loads(g['rule_config'])
                guardrails.append(g)
            self._interview_guardrails_cache[cache_key] = guardrails
            return guardrails

    async def validate_interview_plan(
        self,
        context: InterviewContext,
        planned_questions: list,
        coverage_map: dict
    ) -> GuardrailResult:
        """
        Validate a planned interview against all applicable guardrails.

        Args:
            context: Interview context (sector, role, level)
            planned_questions: List of planned questions with metadata
            coverage_map: Dict of category -> count/percentage

        Returns:
            GuardrailResult with pass/fail status and any violations
        """
        result = GuardrailResult(passed=True)
        guardrails = await self.get_interview_guardrails(context)

        total_questions = len(planned_questions)
        if total_questions == 0:
            result.violations.append(GuardrailViolation(
                guardrail_id="system",
                rule_type="minimum_questions",
                rule_name="non_empty_interview",
                severity=GuardrailSeverity.ERROR,
                violation_message="Interview must contain at least one question"
            ))
            result.passed = False
            return result

        for guardrail in guardrails:
            rule_type = guardrail['rule_type']
            config = guardrail['rule_config']
            severity = GuardrailSeverity(guardrail['severity'])

            violation = None

            # Check each rule type
            if rule_type == 'required_category':
                violation = self._check_required_category(
                    guardrail, config, coverage_map, total_questions
                )

            elif rule_type == 'category_cap':
                violation = self._check_category_cap(
                    guardrail, config, coverage_map, total_questions
                )

            elif rule_type == 'required_competency':
                violation = self._check_required_competency(
                    guardrail, config, planned_questions
                )

            elif rule_type == 'required_topic':
                violation = self._check_required_topic(
                    guardrail, config, planned_questions
                )

            elif rule_type == 'forbidden_topic':
                violation = self._check_forbidden_topic(
                    guardrail, config, planned_questions
                )

            elif rule_type == 'difficulty_range':
                violation = self._check_difficulty_range(
                    guardrail, config, planned_questions
                )

            elif rule_type == 'required_followup':
                violation = self._check_required_followup(
                    guardrail, config, planned_questions
                )

            elif rule_type == 'time_allocation':
                violation = self._check_time_allocation(
                    guardrail, config, planned_questions, total_questions
                )

            elif rule_type == 'sequence_rule':
                violation = self._check_sequence_rule(
                    guardrail, config, planned_questions
                )

            # Record violation if found
            if violation:
                if severity == GuardrailSeverity.ERROR:
                    result.violations.append(violation)
                    result.passed = False
                else:
                    result.warnings.append(violation)

            result.applied_rules.append(guardrail['rule_name'])

        return result

    # ========================================================================
    # INTERVIEW RULE CHECKERS
    # ========================================================================

    def _check_required_category(
        self, guardrail: dict, config: dict,
        coverage_map: dict, total_questions: int
    ) -> Optional[GuardrailViolation]:
        """Check if required category minimum is met"""
        category = config['category']
        min_pct = config['min_percentage']

        actual_count = coverage_map.get(category, 0)
        actual_pct = (actual_count / total_questions) * 100 if total_questions > 0 else 0

        if actual_pct < min_pct:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "category": category,
                    "required_percentage": min_pct,
                    "actual_percentage": round(actual_pct, 1),
                    "actual_count": actual_count,
                    "total_questions": total_questions
                }
            )
        return None

    def _check_category_cap(
        self, guardrail: dict, config: dict,
        coverage_map: dict, total_questions: int
    ) -> Optional[GuardrailViolation]:
        """Check if category cap is exceeded"""
        category = config['category']
        max_pct = config['max_percentage']

        actual_count = coverage_map.get(category, 0)
        actual_pct = (actual_count / total_questions) * 100 if total_questions > 0 else 0

        if actual_pct > max_pct:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "category": category,
                    "max_percentage": max_pct,
                    "actual_percentage": round(actual_pct, 1)
                }
            )
        return None

    def _check_required_competency(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check if required competency is tested"""
        competency = config['competency']
        min_count = config['min_count']

        # Count questions that test this competency
        count = sum(
            1 for q in questions
            if competency in (q.get('competency', []) or [])
            or competency in (q.get('tags', []) or [])
        )

        if count < min_count:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "competency": competency,
                    "required_count": min_count,
                    "actual_count": count
                }
            )
        return None

    def _check_required_topic(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check if required topics are included"""
        required_tags = config['tags']
        min_count = config.get('min_count', 1)

        # Count questions with any of the required tags
        count = sum(
            1 for q in questions
            if any(tag in (q.get('tags', []) or []) for tag in required_tags)
        )

        if count < min_count:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "required_topics": required_tags,
                    "required_count": min_count,
                    "actual_count": count
                }
            )
        return None

    def _check_forbidden_topic(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check that forbidden topics are not included"""
        forbidden_tags = config['tags']

        # Find questions with forbidden tags
        violations = [
            q for q in questions
            if any(tag in (q.get('tags', []) or []) for tag in forbidden_tags)
        ]

        if violations:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "forbidden_topics": forbidden_tags,
                    "violating_questions": [q.get('question_id') for q in violations]
                }
            )
        return None

    def _check_difficulty_range(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check if questions are within required difficulty range"""
        min_diff = config['min']
        max_diff = config['max']

        # Find questions outside range
        violations = [
            q for q in questions
            if q.get('difficulty', 3) < min_diff or q.get('difficulty', 3) > max_diff
        ]

        if violations:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "required_range": f"{min_diff}-{max_diff}",
                    "violations": [
                        {"question_id": q.get('question_id'), "difficulty": q.get('difficulty')}
                        for q in violations
                    ]
                }
            )
        return None

    def _check_required_followup(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check if required categories have followups"""
        categories = config['categories']
        min_followups = config['min_followups']

        # Find questions in target categories without enough followups
        violations = [
            q for q in questions
            if q.get('category') in categories
            and len(q.get('followups', []) or []) < min_followups
        ]

        if violations:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "categories_requiring_followups": categories,
                    "min_followups": min_followups,
                    "questions_missing_followups": len(violations)
                }
            )
        return None

    def _check_time_allocation(
        self, guardrail: dict, config: dict,
        questions: list, total_questions: int
    ) -> Optional[GuardrailViolation]:
        """Check if time allocation for sections is within bounds"""
        section = config['section']
        min_pct = config['min_percentage']
        max_pct = config['max_percentage']

        section_count = sum(1 for q in questions if q.get('section') == section)
        actual_pct = (section_count / total_questions) * 100 if total_questions > 0 else 0

        if actual_pct < min_pct or actual_pct > max_pct:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "section": section,
                    "allowed_range": f"{min_pct}%-{max_pct}%",
                    "actual_percentage": round(actual_pct, 1)
                }
            )
        return None

    def _check_sequence_rule(
        self, guardrail: dict, config: dict, questions: list
    ) -> Optional[GuardrailViolation]:
        """Check if question sequencing follows required pattern"""
        rule = config.get('rule')
        exception_sections = config.get('exception_sections', [])

        if rule == 'difficulty_progression':
            # Check that difficulty generally increases
            main_questions = [
                q for q in questions
                if q.get('section') not in exception_sections
            ]

            if len(main_questions) >= 3:
                difficulties = [q.get('difficulty', 3) for q in main_questions]
                # Check if first third avg < last third avg
                third = len(difficulties) // 3
                first_third_avg = sum(difficulties[:third]) / third if third > 0 else 0
                last_third_avg = sum(difficulties[-third:]) / third if third > 0 else 0

                if first_third_avg > last_third_avg:
                    return GuardrailViolation(
                        guardrail_id=str(guardrail['id']),
                        rule_type=guardrail['rule_type'],
                        rule_name=guardrail['rule_name'],
                        severity=GuardrailSeverity(guardrail['severity']),
                        violation_message=guardrail['violation_message'],
                        details={
                            "rule": rule,
                            "first_third_avg_difficulty": round(first_third_avg, 1),
                            "last_third_avg_difficulty": round(last_third_avg, 1)
                        }
                    )
        return None

    # ========================================================================
    # EVALUATION GUARDRAILS
    # ========================================================================

    async def get_evaluation_guardrails(
        self,
        context: EvaluationContext
    ) -> list:
        """Get all applicable evaluation guardrails for the given context"""
        cache_key = f"{context.sector_slug}:{context.role_slug}:{context.level_slug}:{context.question_category}"
        if cache_key in self._evaluation_guardrails_cache:
            return self._evaluation_guardrails_cache[cache_key]

        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, sector_slug, role_slug, level_slug, question_category,
                       rule_type, rule_config, rule_name, rule_description,
                       violation_message, severity, priority
                FROM evaluation_guardrails
                WHERE is_active = true
                  AND (sector_slug IS NULL OR sector_slug = $1)
                  AND (role_slug IS NULL OR role_slug = $2)
                  AND (level_slug IS NULL OR level_slug = $3)
                  AND (question_category IS NULL OR question_category = $4)
                ORDER BY priority ASC, rule_name ASC
            """, context.sector_slug, context.role_slug,
                context.level_slug, context.question_category)

            guardrails = []
            for row in rows:
                g = dict(row)
                # Parse JSONB rule_config if it's a string
                if isinstance(g.get('rule_config'), str):
                    g['rule_config'] = json.loads(g['rule_config'])
                guardrails.append(g)
            self._evaluation_guardrails_cache[cache_key] = guardrails
            return guardrails

    async def get_sector_scoring_signals(
        self,
        sector_slug: str,
        role_slug: Optional[str] = None
    ) -> dict:
        """Get sector-specific scoring signals organized by dimension"""
        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT signal_type, dimension_slug, signal_text, signal_weight,
                       applies_to_categories, example_good, example_poor
                FROM sector_scoring_signals
                WHERE sector_slug = $1
                  AND (role_slug IS NULL OR role_slug = $2)
                  AND is_active = true
            """, sector_slug, role_slug)

            signals = {
                'positive': [],
                'negative': [],
                'required': [],
                'by_dimension': {}
            }

            for row in rows:
                signal = dict(row)
                signal_type = signal['signal_type']

                if signal_type in signals:
                    signals[signal_type].append(signal)

                dimension = signal['dimension_slug']
                if dimension not in signals['by_dimension']:
                    signals['by_dimension'][dimension] = []
                signals['by_dimension'][dimension].append(signal)

            return signals

    async def get_competency_requirements(
        self,
        role_slug: str,
        level_slug: str,
        sector_slug: Optional[str] = None
    ) -> list:
        """Get competency requirements for role/level/sector combination"""
        cache_key = f"{role_slug}:{level_slug}:{sector_slug}"
        if cache_key in self._competency_requirements_cache:
            return self._competency_requirements_cache[cache_key]

        await self.connect()
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT competency_slug, is_required, minimum_score, weight,
                       expected_depth, must_have_elements, nice_to_have_elements,
                       assessment_notes
                FROM role_competency_requirements
                WHERE role_slug = $1
                  AND level_slug = $2
                  AND (sector_slug IS NULL OR sector_slug = $3)
            """, role_slug, level_slug, sector_slug)

            requirements = [dict(row) for row in rows]
            self._competency_requirements_cache[cache_key] = requirements
            return requirements

    async def validate_evaluation(
        self,
        context: EvaluationContext,
        evaluation_result: dict
    ) -> GuardrailResult:
        """
        Validate an LLM evaluation against all applicable guardrails.

        Args:
            context: Evaluation context (sector, role, level, category)
            evaluation_result: The evaluation output from the LLM

        Returns:
            GuardrailResult with pass/fail status and any violations
        """
        result = GuardrailResult(passed=True)
        guardrails = await self.get_evaluation_guardrails(context)

        for guardrail in guardrails:
            rule_type = guardrail['rule_type']
            config = guardrail['rule_config']
            severity = GuardrailSeverity(guardrail['severity'])

            violation = None

            if rule_type == 'minimum_evidence':
                violation = self._check_minimum_evidence(
                    guardrail, config, evaluation_result
                )

            elif rule_type == 'required_signal':
                violation = self._check_required_signal(
                    guardrail, config, evaluation_result
                )

            elif rule_type == 'red_flag_mandatory':
                violation = self._check_red_flag_mandatory(
                    guardrail, config, evaluation_result
                )

            elif rule_type == 'scoring_threshold':
                violation = self._check_scoring_threshold(
                    guardrail, config, evaluation_result
                )

            elif rule_type == 'required_dimension':
                violation = self._check_required_dimension(
                    guardrail, config, evaluation_result
                )

            # Record violation if found
            if violation:
                if severity == GuardrailSeverity.ERROR:
                    result.violations.append(violation)
                    result.passed = False
                else:
                    result.warnings.append(violation)

            result.applied_rules.append(guardrail['rule_name'])

        return result

    # ========================================================================
    # EVALUATION RULE CHECKERS
    # ========================================================================

    def _check_minimum_evidence(
        self, guardrail: dict, config: dict, evaluation: dict
    ) -> Optional[GuardrailViolation]:
        """Check if evaluation includes minimum evidence quotes"""
        min_quotes = config['min_quotes']

        dimension_scores = evaluation.get('dimension_scores', [])
        for dim_score in dimension_scores:
            evidence = dim_score.get('evidence_quotes', [])
            if len(evidence) < min_quotes:
                return GuardrailViolation(
                    guardrail_id=str(guardrail['id']),
                    rule_type=guardrail['rule_type'],
                    rule_name=guardrail['rule_name'],
                    severity=GuardrailSeverity(guardrail['severity']),
                    violation_message=guardrail['violation_message'],
                    details={
                        "dimension": dim_score.get('dimension'),
                        "required_quotes": min_quotes,
                        "actual_quotes": len(evidence)
                    }
                )
        return None

    def _check_required_signal(
        self, guardrail: dict, config: dict, evaluation: dict
    ) -> Optional[GuardrailViolation]:
        """Check if required signals were looked for"""
        required_signals = config['signals']
        min_count = config.get('min_count', 1)

        # Check in strengths, gaps, and dimension details
        all_signals_found = []
        all_signals_found.extend(evaluation.get('strengths', []))
        all_signals_found.extend(evaluation.get('gaps', []))

        for dim_score in evaluation.get('dimension_scores', []):
            all_signals_found.extend(dim_score.get('evidence_quotes', []))

        # Convert to lowercase for comparison
        signals_text = ' '.join(str(s).lower() for s in all_signals_found)

        found_count = sum(
            1 for signal in required_signals
            if signal.lower() in signals_text
        )

        if found_count < min_count:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "required_signals": required_signals,
                    "min_count": min_count,
                    "found_count": found_count
                }
            )
        return None

    def _check_red_flag_mandatory(
        self, guardrail: dict, config: dict, evaluation: dict
    ) -> Optional[GuardrailViolation]:
        """Check if mandatory red flags were checked"""
        mandatory_flags = config['flags']

        # Check if red_flags_checked field exists and contains mandatory flags
        flags_checked = evaluation.get('red_flags_checked', [])

        missing_flags = [
            flag for flag in mandatory_flags
            if flag not in flags_checked
        ]

        if missing_flags:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "mandatory_flags": mandatory_flags,
                    "missing_flags": missing_flags
                }
            )
        return None

    def _check_scoring_threshold(
        self, guardrail: dict, config: dict, evaluation: dict
    ) -> Optional[GuardrailViolation]:
        """Check if scoring meets minimum thresholds"""
        dimension = config['dimension']
        min_score = config['min_score']
        for_passing = config.get('for_passing', False)

        # Find the dimension score
        dimension_scores = evaluation.get('dimension_scores', [])
        dim_score = next(
            (d for d in dimension_scores if d.get('dimension') == dimension),
            None
        )

        if dim_score and for_passing:
            actual_score = dim_score.get('score', 0)
            if actual_score < min_score:
                return GuardrailViolation(
                    guardrail_id=str(guardrail['id']),
                    rule_type=guardrail['rule_type'],
                    rule_name=guardrail['rule_name'],
                    severity=GuardrailSeverity(guardrail['severity']),
                    violation_message=guardrail['violation_message'],
                    details={
                        "dimension": dimension,
                        "required_score": min_score,
                        "actual_score": actual_score
                    }
                )
        return None

    def _check_required_dimension(
        self, guardrail: dict, config: dict, evaluation: dict
    ) -> Optional[GuardrailViolation]:
        """Check if required dimension was scored"""
        dimension = config['dimension']

        dimension_scores = evaluation.get('dimension_scores', [])
        scored_dimensions = [d.get('dimension') for d in dimension_scores]

        if dimension not in scored_dimensions:
            return GuardrailViolation(
                guardrail_id=str(guardrail['id']),
                rule_type=guardrail['rule_type'],
                rule_name=guardrail['rule_name'],
                severity=GuardrailSeverity(guardrail['severity']),
                violation_message=guardrail['violation_message'],
                details={
                    "required_dimension": dimension,
                    "scored_dimensions": scored_dimensions
                }
            )
        return None

    # ========================================================================
    # GUARDRAIL PROMPT INJECTION
    # ========================================================================

    async def get_interview_generation_prompt_rules(
        self,
        context: InterviewContext
    ) -> str:
        """
        Generate prompt rules for interview generation LLM.
        These rules should be injected into the system prompt.
        """
        guardrails = await self.get_interview_guardrails(context)
        sector_context = None
        if context.sector_slug:
            sector_context = await self.get_sector_context(context.sector_slug)

        rules = []

        # Add sector context rules
        if sector_context:
            rules.append(f"""
## SECTOR-SPECIFIC REQUIREMENTS ({sector_context.name})

Communication Style: {sector_context.communication_style}
Formality Level: {sector_context.formality_level}
Decision Speed Context: {sector_context.decision_speed}

Primary Competencies to Assess:
{chr(10).join(f'- {c}' for c in sector_context.primary_competencies)}

Critical Knowledge Areas:
{chr(10).join(f'- {k}' for k in sector_context.critical_knowledge_areas)}
""")

        # Add guardrail rules
        rules.append("\n## MANDATORY INTERVIEW RULES\n")

        error_rules = [g for g in guardrails if g['severity'] == 'error']
        warning_rules = [g for g in guardrails if g['severity'] == 'warning']

        if error_rules:
            rules.append("### MUST COMPLY (Violations will block interview):\n")
            for g in error_rules:
                config_str = json.dumps(g['rule_config'])
                rules.append(f"- **{g['rule_name']}**: {g['violation_message']} (Config: {config_str})")

        if warning_rules:
            rules.append("\n### SHOULD COMPLY (Warnings logged):\n")
            for g in warning_rules:
                rules.append(f"- {g['rule_name']}: {g['violation_message']}")

        return '\n'.join(rules)

    async def get_evaluation_prompt_rules(
        self,
        context: EvaluationContext
    ) -> str:
        """
        Generate prompt rules for evaluation LLM.
        These rules should be injected into the evaluation system prompt.
        """
        guardrails = await self.get_evaluation_guardrails(context)
        signals = {}
        if context.sector_slug:
            signals = await self.get_sector_scoring_signals(
                context.sector_slug, context.role_slug
            )

        competency_reqs = await self.get_competency_requirements(
            context.role_slug, context.level_slug, context.sector_slug
        )

        rules = []

        # Add sector-specific signals
        if signals:
            rules.append(f"""
## SECTOR-SPECIFIC SCORING SIGNALS

### Positive Signals (look for these):
{chr(10).join(f'- [{s["dimension_slug"]}] {s["signal_text"]} (weight: {s["signal_weight"]})' for s in signals.get('positive', []))}

### Required Signals (MUST be present for passing score):
{chr(10).join(f'- [{s["dimension_slug"]}] {s["signal_text"]}' for s in signals.get('required', []))}

### Red Flags (negative indicators):
{chr(10).join(f'- [{s["dimension_slug"]}] {s["signal_text"]}' for s in signals.get('negative', []))}
""")

        # Add competency requirements
        if competency_reqs:
            rules.append("\n## ROLE-SPECIFIC COMPETENCY REQUIREMENTS\n")
            for req in competency_reqs:
                rules.append(f"""
### {req['competency_slug'].replace('_', ' ').title()}
- Required: {'Yes' if req['is_required'] else 'No'}
- Minimum Score: {req['minimum_score']}
- Weight: {req['weight']}
- Expected Depth: {req['expected_depth']}
- Must Have: {', '.join(req['must_have_elements'] or [])}
""")

        # Add evaluation guardrails
        rules.append("\n## EVALUATION RULES\n")

        for g in guardrails:
            if g['severity'] == 'error':
                rules.append(f"- **REQUIRED**: {g['rule_name']} - {g['violation_message']}")
            else:
                rules.append(f"- {g['rule_name']}: {g['violation_message']}")

        return '\n'.join(rules)

    # ========================================================================
    # VIOLATION LOGGING
    # ========================================================================

    async def log_violation(
        self,
        violation: GuardrailViolation,
        guardrail_type: str,
        session_id: str = None,
        evaluation_id: str = None,
        was_blocked: bool = False,
        resolution: str = None
    ):
        """Log a guardrail violation to the database"""
        await self.connect()
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO guardrail_violations (
                    session_id, evaluation_id, guardrail_id, guardrail_type,
                    rule_type, rule_name, violation_details, severity,
                    was_blocked, resolution
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            """,
                session_id,
                evaluation_id,
                violation.guardrail_id,
                guardrail_type,
                violation.rule_type,
                violation.rule_name,
                json.dumps(violation.details),
                violation.severity.value,
                was_blocked,
                resolution
            )


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

async def validate_interview_against_guardrails(
    sector_slug: Optional[str],
    role_slug: str,
    level_slug: str,
    questions: list,
    coverage_map: dict
) -> GuardrailResult:
    """
    Convenience function to validate an interview plan.

    Args:
        sector_slug: Industry/sector slug (e.g., 'technology', 'finance')
        role_slug: Job role slug (e.g., 'software_eng', 'pm')
        level_slug: Career level slug (e.g., 'junior', 'senior')
        questions: List of planned questions with metadata
        coverage_map: Dict of category -> count

    Returns:
        GuardrailResult with validation status
    """
    engine = GuardrailEngine()
    try:
        context = InterviewContext(
            sector_slug=sector_slug,
            role_slug=role_slug,
            level_slug=level_slug
        )
        return await engine.validate_interview_plan(context, questions, coverage_map)
    finally:
        await engine.close()


async def get_sector_specific_rules(
    sector_slug: str,
    role_slug: str,
    level_slug: str
) -> str:
    """
    Get formatted rules for LLM prompt injection.

    Returns string that should be added to system prompt.
    """
    engine = GuardrailEngine()
    try:
        context = InterviewContext(
            sector_slug=sector_slug,
            role_slug=role_slug,
            level_slug=level_slug
        )
        return await engine.get_interview_generation_prompt_rules(context)
    finally:
        await engine.close()


# ============================================================================
# CLI TEST
# ============================================================================

async def test_guardrails():
    """Test the guardrail system"""
    print("\n" + "=" * 60)
    print("GUARDRAIL ENGINE TEST")
    print("=" * 60)

    engine = GuardrailEngine()
    await engine.connect()

    # Test 1: Get sectors
    print("\n--- Available Sectors ---")
    sectors = await engine.get_all_sectors()
    for s in sectors:
        print(f"  [{s['slug']}] {s['name']}")

    # Test 2: Get interview guardrails for technology/software_eng/senior
    print("\n--- Interview Guardrails (technology/software_eng/senior) ---")
    context = InterviewContext(
        sector_slug='technology',
        role_slug='software_eng',
        level_slug='senior'
    )
    guardrails = await engine.get_interview_guardrails(context)
    for g in guardrails[:5]:
        print(f"  [{g['severity']}] {g['rule_name']}: {g['violation_message'][:50]}...")

    # Test 3: Validate a mock interview plan
    print("\n--- Validating Mock Interview Plan ---")
    mock_questions = [
        {'category': 'behavioral', 'difficulty': 3, 'section': 'warmup', 'tags': ['leadership']},
        {'category': 'technical', 'difficulty': 4, 'section': 'core', 'tags': ['system_design'], 'competency': ['system_design']},
        {'category': 'technical', 'difficulty': 4, 'section': 'core', 'tags': ['algorithms']},
        {'category': 'situational', 'difficulty': 4, 'section': 'core', 'tags': ['problem_solving']},
        {'category': 'situational', 'difficulty': 5, 'section': 'depth', 'tags': ['leadership'], 'competency': ['leadership']},
        {'category': 'general', 'difficulty': 2, 'section': 'wrapup', 'tags': ['reflection']},
    ]
    coverage = {'behavioral': 1, 'technical': 2, 'situational': 2, 'general': 1}

    result = await engine.validate_interview_plan(context, mock_questions, coverage)
    print(f"  Passed: {result.passed}")
    print(f"  Errors: {len([v for v in result.violations if v.severity == GuardrailSeverity.ERROR])}")
    print(f"  Warnings: {len([v for v in result.violations if v.severity == GuardrailSeverity.WARNING])}")

    for v in result.violations:
        print(f"    [{v.severity.value}] {v.rule_name}: {v.violation_message[:50]}...")

    # Test 4: Get prompt rules
    print("\n--- Sample Prompt Rules ---")
    rules = await engine.get_interview_generation_prompt_rules(context)
    print(rules[:1000] + "...")

    await engine.close()
    print("\n[DONE] Guardrail engine test complete")


if __name__ == "__main__":
    asyncio.run(test_guardrails())
