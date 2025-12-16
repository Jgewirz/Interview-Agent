"""
Hybrid Question Generator with Synthetic Fallback

This module implements a hybrid approach:
1. FIRST: Search database for relevant questions
2. SCORE: Evaluate relevance of found questions
3. FALLBACK: If no question meets threshold, generate synthetic question
4. VALIDATE: Ensure synthetic questions meet quality standards
5. LEARN: Optionally save high-quality synthetics back to database

The LLM is "fed" with:
- Database schema and structure
- Example questions from the same sector/role/level
- Scoring rubrics and ideal answer patterns
- Sector-specific competencies and terminology

This grounding ensures synthetic questions are accurate and relevant.
"""

import json
import hashlib
import asyncio
from dataclasses import dataclass, field, asdict
from typing import Optional, Literal
from datetime import datetime
from enum import Enum
import uuid
import os

# Import guardrail engine for sector/role-specific rules
try:
    from guardrail_engine import GuardrailEngine, InterviewContext as GuardrailContext
    GUARDRAILS_AVAILABLE = True
except ImportError:
    GUARDRAILS_AVAILABLE = False
    GuardrailEngine = None
    GuardrailContext = None


class QuestionSource(str, Enum):
    DATABASE = "database"
    SYNTHETIC = "synthetic"
    HYBRID = "hybrid"  # DB question enhanced by LLM


class QuestionCategory(str, Enum):
    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SITUATIONAL = "situational"
    GENERAL = "general"


@dataclass
class SectorContext:
    """Complete context about a sector for LLM grounding."""
    sector_slug: str
    sector_name: str
    description: str
    core_competencies: list[dict]  # [{slug, name, description, is_core}]
    common_roles: list[str]
    industry_terms: list[str]
    regulatory_considerations: list[str]
    example_companies: list[str]


@dataclass
class RoleContext:
    """Complete context about a role for LLM grounding."""
    role_slug: str
    role_name: str
    description: str
    key_responsibilities: list[str]
    required_skills: list[str]
    success_metrics: list[str]
    typical_challenges: list[str]


@dataclass
class LevelContext:
    """Context about experience level."""
    level_slug: str
    level_name: str
    years_experience: str
    expected_depth: str
    decision_scope: str
    leadership_expectation: str


@dataclass
class ExampleQuestion:
    """Example question from database for few-shot learning."""
    question_text: str
    category: str
    difficulty: int
    competencies: list[str]
    ideal_answer_elements: list[str]
    followups: list[str]
    what_interviewer_looks_for: str


@dataclass
class GenerationContext:
    """Complete context fed to LLM for synthetic generation."""
    sector: SectorContext
    role: RoleContext
    level: LevelContext
    target_category: QuestionCategory
    target_competencies: list[str]
    target_difficulty: int
    example_questions: list[ExampleQuestion]
    scoring_rubric_summary: str
    constraints: list[str]


@dataclass
class ScoringRubricElement:
    """Element of a scoring rubric for a question."""
    dimension: str
    weight: float
    score_1_description: str
    score_3_description: str
    score_5_description: str
    positive_signals: list[str]
    red_flags: list[str]


@dataclass
class SyntheticQuestion:
    """A synthetically generated question with full metadata."""
    id: str
    question_text: str
    category: QuestionCategory
    difficulty: int
    competencies: list[str]

    # LLM-generated supporting content
    context: Optional[str] = None  # Situational context if needed
    ideal_answer_elements: list[str] = field(default_factory=list)
    what_interviewer_looks_for: str = ""
    followup_questions: list[str] = field(default_factory=list)
    probe_questions: list[str] = field(default_factory=list)
    red_flags: list[str] = field(default_factory=list)

    # Scoring rubric
    scoring_rubric: list[ScoringRubricElement] = field(default_factory=list)

    # Metadata
    source: QuestionSource = QuestionSource.SYNTHETIC
    sector_slug: str = ""
    role_slug: str = ""
    level_slug: str = ""
    generation_confidence: float = 0.0
    generation_reasoning: str = ""

    # Quality tracking
    is_validated: bool = False
    validation_score: Optional[float] = None
    human_reviewed: bool = False
    times_used: int = 0
    avg_response_quality: Optional[float] = None

    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_db_format(self) -> dict:
        """Convert to format suitable for database insertion."""
        return {
            "id": self.id,
            "question_text": self.question_text,
            "category": self.category.value,
            "difficulty": self.difficulty,
            "competency": self.competencies[0] if self.competencies else None,
            "tags": self.competencies,
            "context": self.context,
            "ideal_answer_elements": self.ideal_answer_elements,
            "what_interviewer_looks_for": self.what_interviewer_looks_for,
            "follow_up_questions": self.followup_questions,
            "probe_questions": self.probe_questions,
            "red_flags": self.red_flags,
            "source": "synthetic",
            "sector_id": self.sector_slug,
            "is_derived": True,
        }


@dataclass
class RelevanceScore:
    """Score indicating how relevant a DB question is to the request."""
    question_id: str
    overall_score: float  # 0.0 - 1.0
    sector_match: float
    role_match: float
    level_match: float
    competency_match: float
    category_match: float
    reasoning: str


@dataclass
class QuestionSearchResult:
    """Result of searching for questions."""
    found_questions: list[dict]
    relevance_scores: list[RelevanceScore]
    best_match_score: float
    recommendation: Literal["use_database", "generate_synthetic", "enhance_existing"]
    reasoning: str


# Relevance threshold - below this, generate synthetic
RELEVANCE_THRESHOLD = 0.75  # Increased to require better sector/role match
ENHANCEMENT_THRESHOLD = 0.75  # Disabled - go straight to synthetic when below relevance threshold


class SectorKnowledgeBase:
    """
    Knowledge base containing sector-specific information for grounding.
    This is what we "feed" the LLM to ensure accurate generation.
    """

    SECTORS = {
        "technology": SectorContext(
            sector_slug="technology",
            sector_name="Technology",
            description="Software development, IT infrastructure, data science, and digital products",
            core_competencies=[
                {"slug": "system_design", "name": "System Design", "description": "Designing scalable, maintainable software systems", "is_core": True},
                {"slug": "algorithms", "name": "Algorithms & Data Structures", "description": "Efficient problem-solving with optimal time/space complexity", "is_core": True},
                {"slug": "code_quality", "name": "Code Quality", "description": "Writing clean, testable, maintainable code", "is_core": True},
                {"slug": "debugging", "name": "Debugging & Troubleshooting", "description": "Systematic problem identification and resolution", "is_core": False},
                {"slug": "technical_communication", "name": "Technical Communication", "description": "Explaining complex concepts clearly", "is_core": False},
                {"slug": "agile_practices", "name": "Agile Practices", "description": "Working in iterative, collaborative development cycles", "is_core": False},
            ],
            common_roles=["Software Engineer", "Data Scientist", "DevOps Engineer", "Product Manager", "Engineering Manager"],
            industry_terms=["microservices", "CI/CD", "cloud-native", "API", "scalability", "latency", "throughput", "technical debt", "sprint", "deployment"],
            regulatory_considerations=["GDPR", "SOC2", "data privacy", "accessibility (ADA/WCAG)"],
            example_companies=["Google", "Amazon", "Microsoft", "Meta", "Apple", "Netflix", "Stripe", "Airbnb"],
        ),
        "healthcare": SectorContext(
            sector_slug="healthcare",
            sector_name="Healthcare",
            description="Medical care, patient services, clinical operations, and health administration",
            core_competencies=[
                {"slug": "patient_care", "name": "Patient Care & Safety", "description": "Prioritizing patient wellbeing and safety in all decisions", "is_core": True},
                {"slug": "clinical_judgment", "name": "Clinical Judgment", "description": "Making sound medical decisions based on evidence and assessment", "is_core": True},
                {"slug": "hipaa_compliance", "name": "HIPAA & Compliance", "description": "Protecting patient privacy and following healthcare regulations", "is_core": True},
                {"slug": "documentation", "name": "Medical Documentation", "description": "Accurate, timely, complete medical record keeping", "is_core": False},
                {"slug": "interdisciplinary", "name": "Interdisciplinary Collaboration", "description": "Working effectively with diverse healthcare teams", "is_core": False},
                {"slug": "crisis_response", "name": "Crisis Response", "description": "Handling medical emergencies with composure", "is_core": False},
            ],
            common_roles=["Registered Nurse", "Physician", "Medical Administrator", "Lab Technician", "Pharmacist", "Physical Therapist"],
            industry_terms=["EMR/EHR", "diagnosis", "treatment plan", "patient outcomes", "rounds", "handoff", "triage", "discharge", "vital signs"],
            regulatory_considerations=["HIPAA", "Joint Commission", "CMS regulations", "state licensing", "informed consent"],
            example_companies=["Mayo Clinic", "Kaiser Permanente", "Cleveland Clinic", "Johns Hopkins", "HCA Healthcare"],
        ),
        "finance": SectorContext(
            sector_slug="finance",
            sector_name="Finance",
            description="Banking, investment, accounting, insurance, and financial services",
            core_competencies=[
                {"slug": "financial_modeling", "name": "Financial Modeling", "description": "Building accurate financial models and projections", "is_core": True},
                {"slug": "risk_assessment", "name": "Risk Assessment", "description": "Identifying, quantifying, and mitigating financial risks", "is_core": True},
                {"slug": "regulatory_compliance", "name": "Regulatory Compliance", "description": "Adhering to financial regulations and reporting requirements", "is_core": True},
                {"slug": "analytical_thinking", "name": "Analytical Thinking", "description": "Analyzing complex financial data to derive insights", "is_core": False},
                {"slug": "client_relations", "name": "Client Relations", "description": "Building trust and managing client relationships", "is_core": False},
                {"slug": "attention_to_detail", "name": "Attention to Detail", "description": "Ensuring accuracy in financial calculations and reporting", "is_core": False},
            ],
            common_roles=["Financial Analyst", "Investment Banker", "Accountant", "Portfolio Manager", "Compliance Officer", "Risk Manager"],
            industry_terms=["ROI", "P&L", "balance sheet", "due diligence", "valuation", "hedge", "portfolio", "equity", "derivatives", "liquidity"],
            regulatory_considerations=["SEC regulations", "SOX compliance", "Basel III", "AML/KYC", "FINRA", "Dodd-Frank"],
            example_companies=["Goldman Sachs", "JPMorgan", "BlackRock", "Vanguard", "Morgan Stanley", "Fidelity"],
        ),
        "government": SectorContext(
            sector_slug="government",
            sector_name="Government",
            description="Public sector administration, policy, and civil service",
            core_competencies=[
                {"slug": "public_service", "name": "Public Service Orientation", "description": "Commitment to serving the public interest", "is_core": True},
                {"slug": "compliance", "name": "Compliance & Regulations", "description": "Following government procedures and regulations", "is_core": True},
                {"slug": "stakeholder_mgmt", "name": "Stakeholder Management", "description": "Balancing diverse constituent needs", "is_core": True},
                {"slug": "policy_analysis", "name": "Policy Analysis", "description": "Evaluating policy options and impacts", "is_core": False},
                {"slug": "documentation", "name": "Documentation & Reporting", "description": "Maintaining accurate public records", "is_core": False},
                {"slug": "ethics", "name": "Ethics & Integrity", "description": "Upholding ethical standards in public service", "is_core": False},
            ],
            common_roles=["Policy Analyst", "Program Manager", "Administrative Officer", "Inspector", "Budget Analyst", "Public Affairs Specialist"],
            industry_terms=["appropriations", "constituent services", "procurement", "grant management", "rulemaking", "oversight", "interagency"],
            regulatory_considerations=["FOIA", "ethics rules", "procurement regulations", "EEO", "Hatch Act"],
            example_companies=["Federal agencies", "State governments", "Local municipalities", "Public utilities"],
        ),
        "legal": SectorContext(
            sector_slug="legal",
            sector_name="Legal",
            description="Legal services, law practice, and compliance",
            core_competencies=[
                {"slug": "legal_research", "name": "Legal Research", "description": "Thorough research of case law, statutes, and regulations", "is_core": True},
                {"slug": "case_analysis", "name": "Case Analysis", "description": "Analyzing facts and applying legal principles", "is_core": True},
                {"slug": "ethics", "name": "Legal Ethics", "description": "Adhering to professional responsibility rules", "is_core": True},
                {"slug": "client_communication", "name": "Client Communication", "description": "Explaining legal matters clearly to clients", "is_core": False},
                {"slug": "negotiation", "name": "Negotiation", "description": "Advocating effectively in negotiations", "is_core": False},
                {"slug": "attention_to_detail", "name": "Attention to Detail", "description": "Precision in legal documents and analysis", "is_core": False},
            ],
            common_roles=["Attorney", "Paralegal", "Legal Secretary", "Compliance Officer", "Contract Manager", "Legal Counsel"],
            industry_terms=["discovery", "deposition", "brief", "motion", "litigation", "due diligence", "privilege", "precedent", "statute of limitations"],
            regulatory_considerations=["Bar rules", "client confidentiality", "conflicts of interest", "court rules", "ethics opinions"],
            example_companies=["Am Law 100 firms", "In-house legal departments", "Government legal offices", "Legal aid organizations"],
        ),
        "education": SectorContext(
            sector_slug="education",
            sector_name="Education",
            description="Teaching, administration, and educational services",
            core_competencies=[
                {"slug": "pedagogy", "name": "Pedagogy", "description": "Effective teaching methods and learning theory", "is_core": True},
                {"slug": "curriculum_design", "name": "Curriculum Design", "description": "Developing effective learning experiences", "is_core": True},
                {"slug": "student_engagement", "name": "Student Engagement", "description": "Motivating and connecting with learners", "is_core": True},
                {"slug": "assessment", "name": "Assessment & Evaluation", "description": "Measuring learning outcomes fairly", "is_core": False},
                {"slug": "classroom_mgmt", "name": "Classroom Management", "description": "Creating productive learning environments", "is_core": False},
                {"slug": "differentiation", "name": "Differentiation", "description": "Adapting instruction for diverse learners", "is_core": False},
            ],
            common_roles=["Teacher", "Professor", "Principal", "Curriculum Specialist", "School Counselor", "Instructional Designer"],
            industry_terms=["IEP", "differentiation", "formative assessment", "learning objectives", "scaffolding", "Bloom's taxonomy", "SEL"],
            regulatory_considerations=["FERPA", "IDEA", "Title IX", "accreditation standards", "state standards"],
            example_companies=["K-12 districts", "Universities", "EdTech companies", "Training organizations"],
        ),
        "retail": SectorContext(
            sector_slug="retail",
            sector_name="Retail",
            description="Consumer goods sales, merchandising, and store operations",
            core_competencies=[
                {"slug": "customer_service", "name": "Customer Service", "description": "Delivering exceptional customer experiences", "is_core": True},
                {"slug": "sales", "name": "Sales", "description": "Converting opportunities and meeting targets", "is_core": True},
                {"slug": "inventory_mgmt", "name": "Inventory Management", "description": "Optimizing stock levels and reducing shrinkage", "is_core": True},
                {"slug": "merchandising", "name": "Merchandising", "description": "Product presentation and visual displays", "is_core": False},
                {"slug": "team_leadership", "name": "Team Leadership", "description": "Managing and motivating retail teams", "is_core": False},
                {"slug": "loss_prevention", "name": "Loss Prevention", "description": "Protecting assets and reducing theft", "is_core": False},
            ],
            common_roles=["Store Manager", "Sales Associate", "Buyer", "Merchandiser", "District Manager", "Loss Prevention"],
            industry_terms=["conversion rate", "ATV", "UPT", "shrinkage", "planogram", "comp sales", "traffic", "margin", "markdown"],
            regulatory_considerations=["Consumer protection", "labor laws", "PCI compliance", "accessibility"],
            example_companies=["Walmart", "Target", "Costco", "Home Depot", "Best Buy", "Nordstrom"],
        ),
        "real_estate": SectorContext(
            sector_slug="real_estate",
            sector_name="Real Estate",
            description="Property sales, management, and development",
            core_competencies=[
                {"slug": "negotiation", "name": "Negotiation", "description": "Achieving favorable terms for clients", "is_core": True},
                {"slug": "market_analysis", "name": "Market Analysis", "description": "Understanding local market conditions and trends", "is_core": True},
                {"slug": "client_relations", "name": "Client Relations", "description": "Building long-term client relationships", "is_core": True},
                {"slug": "property_valuation", "name": "Property Valuation", "description": "Accurately assessing property values", "is_core": False},
                {"slug": "legal_compliance", "name": "Legal Compliance", "description": "Following real estate laws and regulations", "is_core": False},
                {"slug": "networking", "name": "Networking", "description": "Building referral networks and industry connections", "is_core": False},
            ],
            common_roles=["Real Estate Agent", "Broker", "Property Manager", "Appraiser", "Leasing Agent", "Development Manager"],
            industry_terms=["MLS", "closing costs", "escrow", "contingency", "appraisal", "inspection", "title", "HOA", "cap rate"],
            regulatory_considerations=["Fair Housing Act", "licensing requirements", "disclosure laws", "agency relationships"],
            example_companies=["Keller Williams", "RE/MAX", "Coldwell Banker", "CBRE", "JLL", "Cushman & Wakefield"],
        ),
        "hospitality": SectorContext(
            sector_slug="hospitality",
            sector_name="Hospitality",
            description="Hotels, restaurants, events, and tourism",
            core_competencies=[
                {"slug": "guest_experience", "name": "Guest Experience", "description": "Creating memorable guest experiences", "is_core": True},
                {"slug": "operations", "name": "Operations Management", "description": "Ensuring smooth daily operations", "is_core": True},
                {"slug": "crisis_mgmt", "name": "Crisis Management", "description": "Handling guest issues and emergencies", "is_core": True},
                {"slug": "team_leadership", "name": "Team Leadership", "description": "Managing diverse hospitality teams", "is_core": False},
                {"slug": "attention_to_detail", "name": "Attention to Detail", "description": "Maintaining high service standards", "is_core": False},
                {"slug": "revenue_mgmt", "name": "Revenue Management", "description": "Optimizing pricing and occupancy", "is_core": False},
            ],
            common_roles=["Hotel Manager", "Restaurant Manager", "Chef", "Event Coordinator", "Front Desk", "Concierge"],
            industry_terms=["RevPAR", "ADR", "occupancy", "turnover", "covers", "F&B", "housekeeping", "front of house", "back of house"],
            regulatory_considerations=["Health codes", "liquor licensing", "ADA compliance", "fire safety", "labor laws"],
            example_companies=["Marriott", "Hilton", "Hyatt", "Four Seasons", "Ritz-Carlton", "IHG"],
        ),
        "manufacturing": SectorContext(
            sector_slug="manufacturing",
            sector_name="Manufacturing",
            description="Production, quality control, and industrial operations",
            core_competencies=[
                {"slug": "process_optimization", "name": "Process Optimization", "description": "Improving efficiency and reducing waste", "is_core": True},
                {"slug": "safety", "name": "Safety & Compliance", "description": "Maintaining safe working conditions", "is_core": True},
                {"slug": "quality_control", "name": "Quality Control", "description": "Ensuring product quality standards", "is_core": True},
                {"slug": "lean_manufacturing", "name": "Lean Manufacturing", "description": "Applying lean principles to reduce waste", "is_core": False},
                {"slug": "team_leadership", "name": "Team Leadership", "description": "Managing production teams", "is_core": False},
                {"slug": "equipment_maintenance", "name": "Equipment Maintenance", "description": "Ensuring reliable equipment operation", "is_core": False},
            ],
            common_roles=["Production Manager", "Quality Engineer", "Plant Manager", "Process Engineer", "Safety Manager", "Operations Director"],
            industry_terms=["OEE", "yield", "throughput", "downtime", "Six Sigma", "Kaizen", "5S", "SOP", "batch", "continuous improvement"],
            regulatory_considerations=["OSHA", "EPA", "ISO standards", "FDA (if applicable)", "industry-specific regulations"],
            example_companies=["Toyota", "GE", "3M", "Caterpillar", "Boeing", "Procter & Gamble"],
        ),
        "construction": SectorContext(
            sector_slug="construction",
            sector_name="Construction",
            description="Building, infrastructure, and project management",
            core_competencies=[
                {"slug": "project_planning", "name": "Project Planning", "description": "Planning and scheduling construction projects", "is_core": True},
                {"slug": "site_safety", "name": "Site Safety", "description": "Ensuring safe construction sites", "is_core": True},
                {"slug": "budget_mgmt", "name": "Budget Management", "description": "Managing project budgets and costs", "is_core": True},
                {"slug": "regulatory_compliance", "name": "Regulatory Compliance", "description": "Following building codes and permits", "is_core": False},
                {"slug": "team_coordination", "name": "Team Coordination", "description": "Coordinating subcontractors and crews", "is_core": False},
                {"slug": "problem_solving", "name": "Problem Solving", "description": "Resolving on-site issues quickly", "is_core": False},
            ],
            common_roles=["Project Manager", "Superintendent", "Estimator", "Safety Officer", "Site Manager", "Construction Manager"],
            industry_terms=["RFI", "change order", "punch list", "submittal", "milestone", "GC", "subcontractor", "bid", "scope"],
            regulatory_considerations=["OSHA", "building codes", "permits", "environmental regulations", "prevailing wage"],
            example_companies=["Turner Construction", "Bechtel", "Skanska", "Kiewit", "Fluor", "AECOM"],
        ),
        "logistics": SectorContext(
            sector_slug="logistics",
            sector_name="Logistics",
            description="Supply chain, transportation, and distribution",
            core_competencies=[
                {"slug": "logistics_optimization", "name": "Logistics Optimization", "description": "Optimizing transportation and distribution", "is_core": True},
                {"slug": "vendor_mgmt", "name": "Vendor Management", "description": "Managing supplier relationships", "is_core": True},
                {"slug": "forecasting", "name": "Demand Forecasting", "description": "Predicting demand accurately", "is_core": True},
                {"slug": "inventory_mgmt", "name": "Inventory Management", "description": "Optimizing inventory levels", "is_core": False},
                {"slug": "problem_solving", "name": "Problem Solving", "description": "Resolving supply chain disruptions", "is_core": False},
                {"slug": "data_analysis", "name": "Data Analysis", "description": "Using data to improve operations", "is_core": False},
            ],
            common_roles=["Supply Chain Manager", "Logistics Coordinator", "Warehouse Manager", "Procurement Manager", "Transportation Manager"],
            industry_terms=["lead time", "safety stock", "SKU", "3PL", "LTL", "FTL", "WMS", "TMS", "cross-docking", "last mile"],
            regulatory_considerations=["DOT regulations", "customs compliance", "hazmat regulations", "import/export laws"],
            example_companies=["Amazon Logistics", "FedEx", "UPS", "DHL", "XPO Logistics", "C.H. Robinson"],
        ),
        "media": SectorContext(
            sector_slug="media",
            sector_name="Media",
            description="Content creation, publishing, marketing, and entertainment",
            core_competencies=[
                {"slug": "creative_direction", "name": "Creative Direction", "description": "Developing compelling creative concepts", "is_core": True},
                {"slug": "audience_engagement", "name": "Audience Engagement", "description": "Understanding and growing audiences", "is_core": True},
                {"slug": "deadline_mgmt", "name": "Deadline Management", "description": "Delivering quality work on tight timelines", "is_core": True},
                {"slug": "storytelling", "name": "Storytelling", "description": "Crafting compelling narratives", "is_core": False},
                {"slug": "collaboration", "name": "Collaboration", "description": "Working with diverse creative teams", "is_core": False},
                {"slug": "trend_awareness", "name": "Trend Awareness", "description": "Staying current with media trends", "is_core": False},
            ],
            common_roles=["Content Producer", "Editor", "Marketing Manager", "Social Media Manager", "Creative Director", "Journalist"],
            industry_terms=["engagement", "reach", "impressions", "editorial calendar", "content strategy", "SEO", "viral", "pitch", "byline"],
            regulatory_considerations=["Copyright", "FTC disclosure", "defamation laws", "privacy regulations"],
            example_companies=["Disney", "Netflix", "Warner Bros", "New York Times", "Condé Nast", "ViacomCBS"],
        ),
        "nonprofit": SectorContext(
            sector_slug="nonprofit",
            sector_name="Nonprofit",
            description="Charitable organizations, foundations, and social services",
            core_competencies=[
                {"slug": "mission_alignment", "name": "Mission Alignment", "description": "Connecting work to organizational mission", "is_core": True},
                {"slug": "donor_relations", "name": "Donor Relations", "description": "Building and maintaining donor relationships", "is_core": True},
                {"slug": "impact_measurement", "name": "Impact Measurement", "description": "Measuring and communicating outcomes", "is_core": True},
                {"slug": "fundraising", "name": "Fundraising", "description": "Securing financial support", "is_core": False},
                {"slug": "volunteer_mgmt", "name": "Volunteer Management", "description": "Recruiting and managing volunteers", "is_core": False},
                {"slug": "grant_writing", "name": "Grant Writing", "description": "Writing successful grant proposals", "is_core": False},
            ],
            common_roles=["Executive Director", "Development Director", "Program Manager", "Grant Writer", "Volunteer Coordinator", "Communications Manager"],
            industry_terms=["donor retention", "annual fund", "major gifts", "impact report", "theory of change", "capacity building", "board governance"],
            regulatory_considerations=["501(c)(3) requirements", "donor disclosure", "grant compliance", "nonprofit governance"],
            example_companies=["Red Cross", "United Way", "Habitat for Humanity", "Gates Foundation", "YMCA"],
        ),
    }

    LEVELS = {
        "intern": LevelContext(
            level_slug="intern",
            level_name="Intern",
            years_experience="0-1 years",
            expected_depth="Basic understanding, learning orientation",
            decision_scope="Task-level decisions with guidance",
            leadership_expectation="None - focus on learning",
        ),
        "junior": LevelContext(
            level_slug="junior",
            level_name="Junior",
            years_experience="1-2 years",
            expected_depth="Solid fundamentals, growing independence",
            decision_scope="Individual task decisions",
            leadership_expectation="Self-management",
        ),
        "mid": LevelContext(
            level_slug="mid",
            level_name="Mid-Level",
            years_experience="2-5 years",
            expected_depth="Strong execution, project ownership",
            decision_scope="Project-level decisions",
            leadership_expectation="Mentoring juniors, project leadership",
        ),
        "senior": LevelContext(
            level_slug="senior",
            level_name="Senior",
            years_experience="5-8 years",
            expected_depth="Expert execution, system thinking",
            decision_scope="Cross-functional decisions",
            leadership_expectation="Technical leadership, team influence",
        ),
        "staff": LevelContext(
            level_slug="staff",
            level_name="Staff",
            years_experience="8-12 years",
            expected_depth="Strategic thinking, organizational impact",
            decision_scope="Organization-wide technical decisions",
            leadership_expectation="Setting technical direction",
        ),
        "principal": LevelContext(
            level_slug="principal",
            level_name="Principal",
            years_experience="12+ years",
            expected_depth="Industry expertise, thought leadership",
            decision_scope="Company-wide strategic decisions",
            leadership_expectation="External thought leadership",
        ),
        "manager": LevelContext(
            level_slug="manager",
            level_name="Manager",
            years_experience="Varies",
            expected_depth="People leadership, team performance",
            decision_scope="Team-level decisions",
            leadership_expectation="Direct people management",
        ),
        "director": LevelContext(
            level_slug="director",
            level_name="Director",
            years_experience="Varies",
            expected_depth="Department strategy, executive alignment",
            decision_scope="Department-wide decisions",
            leadership_expectation="Multi-team leadership",
        ),
    }

    @classmethod
    def get_sector(cls, slug: str) -> Optional[SectorContext]:
        return cls.SECTORS.get(slug)

    @classmethod
    def get_level(cls, slug: str) -> Optional[LevelContext]:
        return cls.LEVELS.get(slug)

    @classmethod
    def get_all_sectors(cls) -> list[SectorContext]:
        return list(cls.SECTORS.values())


# =============================================================================
# PROMPT TEMPLATES FOR SYNTHETIC GENERATION
# =============================================================================

SYNTHETIC_QUESTION_PROMPT = """# Generate Interview Question

You are an expert interview designer creating a highly realistic, role-native interview question.

## CORE GENERATION PRINCIPLES

1. **Role-Native**: The question must feel native to this specific sector and role - not generic
2. **Task-Anchored**: Anchor questions in real tasks, tools, or workflows this role actually encounters
3. **Concrete Framing**: Prefer concrete situational framing over abstract behavioral phrasing
4. **Domain Expertise**: Assume the interviewer has domain familiarity - use appropriate terminology
5. **Realistic Consequences**: Reflect real stakes (patient impact, errors, compliance, deadlines)

## Target Context

**Sector**: {sector_name}
{sector_description}

**Role**: {role_name}
Key responsibilities: {role_responsibilities}

**Level**: {level_name} ({years_experience})
Expected depth: {expected_depth}
Decision scope: {decision_scope}

**Question Category**: {category}
**Target Competencies**: {target_competencies}
**Target Difficulty**: {difficulty}/5

## Sector-Specific Context

**Core Competencies in {sector_name}**:
{sector_competencies}

**Industry Terminology to Use**:
{industry_terms}

**Regulatory Considerations**:
{regulatory_considerations}

{sector_specific_guidance}

## Role-Specific Focus Areas

{role_specific_guidance}

## Level Calibration for {level_name}

{level_calibration}

## Example Questions (for reference style/depth)

{example_questions}

## Question Type Guidelines

{category_guidelines}

{guardrail_rules}

## QUALITY SIGNALS - Strong Questions:
- Describe a SPECIFIC situation rather than a vague challenge
- Implicitly test the listed competencies without being obvious
- Allow clear differentiation between strong and weak answers
- Reflect what a REAL hiring manager in this role would care about
- Use domain-appropriate language (not corporate/consulting jargon for clinical roles)

## Output Format

Generate a complete interview question package in this JSON format:

```json
{{
  "question_text": "The main interview question - concrete and scenario-based",
  "context": "Situational context if needed (null for behavioral)",
  "category": "{category}",
  "difficulty": {difficulty},
  "competencies": ["competency1", "competency2"],
  "ideal_answer_elements": [
    "Key element 1 a strong answer should include",
    "Key element 2",
    "Key element 3",
    "Key element 4"
  ],
  "what_interviewer_looks_for": "2-3 sentence description of what demonstrates a strong answer",
  "followup_questions": [
    "Follow-up question 1 to probe deeper",
    "Follow-up question 2"
  ],
  "probe_questions": [
    "Clarifying question if answer is vague",
    "Question to get more specific details"
  ],
  "red_flags": [
    "Warning sign 1 in a weak answer",
    "Warning sign 2"
  ],
  "scoring_rubric": [
    {{
      "dimension": "relevance",
      "weight": 1.0,
      "score_1_description": "What a 1/5 answer looks like",
      "score_3_description": "What a 3/5 answer looks like",
      "score_5_description": "What a 5/5 answer looks like",
      "positive_signals": ["signal1", "signal2"],
      "red_flags": ["flag1", "flag2"]
    }}
  ],
  "generation_confidence": 0.95,
  "generation_reasoning": "Brief explanation of why this question is appropriate for this role"
}}
```

Generate a question that a REAL hiring manager at a {sector_name} organization would ask a {level_name} {role_name} candidate. The question should feel authentic to someone who actually works in this field.
"""

CATEGORY_GUIDELINES = {
    "behavioral": """
**Behavioral Question Guidelines** (STAR Format):
- Ask about PAST experiences (not hypotheticals)
- Start with "Tell me about a time when..." or "Describe a situation where..."
- Focus on specific, concrete examples
- Should reveal actual behavior patterns
- Test stated competencies through past actions
""",
    "technical": """
**Technical Question Guidelines**:
- Test specific technical knowledge or skills
- Should be answerable based on expertise
- Include problem-solving elements appropriate to level
- For {level_name}: expect {expected_depth}
- Can include "How would you..." for approach questions
""",
    "situational": """
**Situational Question Guidelines** (Hypothetical):
- Present a realistic scenario the candidate might face
- Ask how they WOULD handle the situation
- Include enough context to make it specific
- Test decision-making and problem-solving approach
- Should reveal thought process and values
""",
    "general": """
**General Question Guidelines**:
- Career motivation and goals
- Company/role interest
- Self-awareness and reflection
- Cultural fit and values alignment
- Keep straightforward and open-ended
""",
}

# =============================================================================
# SECTOR-SPECIFIC GUIDANCE
# =============================================================================

SECTOR_SPECIFIC_GUIDANCE = {
    "healthcare": """
## Healthcare Sector Guidance

For clinical/operational healthcare roles, emphasize:
- **Patient Interaction**: Direct care scenarios, patient communication, comfort
- **Safety & Compliance**: HIPAA, infection control, medication safety, documentation accuracy
- **Workflow Pressure**: Time constraints, multiple patients, interruptions, prioritization
- **Team Coordination**: Working with nurses, physicians, front-desk, specialists
- **Documentation**: EMR/EHR systems, charting accuracy, handoff communication

Use healthcare terminology, not corporate/consulting language. Reflect realistic consequences:
- Patient safety impact
- Documentation errors and liability
- Compliance violations
- Care coordination failures
- Patient satisfaction and trust
""",
    "finance": """
## Finance Sector Guidance

For finance roles, emphasize:
- **Regulatory Compliance**: SEC, SOX, audit requirements, fiduciary duty
- **Risk Assessment**: Quantifying risk, stress testing, scenario analysis
- **Data Accuracy**: Financial reporting, reconciliation, audit trails
- **Client/Stakeholder Communication**: Explaining complex financial concepts
- **Time-Sensitive Decisions**: Quarter-end, market volatility, deadline pressure

Use finance terminology and reflect real stakes: financial loss, regulatory penalties, client trust.
""",
    "technology": """
## Technology Sector Guidance

For tech roles, emphasize:
- **System Reliability**: Uptime, incident response, production issues
- **Code Quality**: Reviews, technical debt, maintainability
- **Collaboration**: Cross-functional teams, remote work, async communication
- **Learning & Adaptation**: New technologies, changing requirements
- **Scale & Performance**: User growth, system limits, optimization

Use technical terminology appropriate to the specific role (backend, frontend, DevOps, data, etc.).
""",
    "construction": """
## Construction Sector Guidance

For construction roles, emphasize:
- **Safety**: OSHA compliance, site hazards, PPE, incident prevention
- **Project Coordination**: Schedules, subcontractors, material logistics
- **Quality Control**: Specifications, inspections, rework prevention
- **Budget Management**: Cost overruns, change orders, material costs
- **Weather & Site Conditions**: Delays, adaptations, contingency planning

Use industry terminology and reflect real stakes: worker safety, project delays, cost overruns.
""",
    "retail": """
## Retail Sector Guidance

For retail roles, emphasize:
- **Customer Experience**: Service recovery, handling complaints, building loyalty
- **Sales Performance**: Metrics, conversion, upselling, product knowledge
- **Inventory Management**: Stock levels, shrinkage, merchandising
- **Team Leadership**: Scheduling, training, peak periods
- **Loss Prevention**: Theft, fraud, cash handling

Reflect real-world retail pressures: holiday rushes, difficult customers, staffing challenges.
""",
    "legal": """
## Legal Sector Guidance

For legal roles, emphasize:
- **Client Confidentiality**: Attorney-client privilege, document security
- **Deadline Management**: Filing deadlines, court dates, statute of limitations
- **Research & Analysis**: Case law, precedent, regulatory interpretation
- **Documentation**: Contract drafting, discovery, evidence handling
- **Ethical Obligations**: Conflicts of interest, professional responsibility

Use legal terminology and reflect stakes: case outcomes, liability, professional discipline.
""",
    "education": """
## Education Sector Guidance

For education roles, emphasize:
- **Student Outcomes**: Learning objectives, assessment, differentiation
- **Classroom Management**: Behavior, engagement, safety
- **Parent/Guardian Communication**: Conferences, concerns, collaboration
- **Curriculum & Standards**: Alignment, adaptation, compliance
- **Special Needs**: IEPs, accommodations, inclusion

Reflect educational realities: diverse learners, limited resources, regulatory requirements.
""",
    "government": """
## Government Sector Guidance

For government roles, emphasize:
- **Public Accountability**: Transparency, ethics, citizen service
- **Policy Compliance**: Regulations, procedures, documentation
- **Stakeholder Management**: Elected officials, agencies, public
- **Budget Constraints**: Fiscal responsibility, procurement rules
- **Process Improvement**: Efficiency within bureaucratic frameworks

Use appropriate government terminology and reflect public sector constraints.
""",
}

# =============================================================================
# ROLE-SPECIFIC GUIDANCE
# =============================================================================

ROLE_SPECIFIC_GUIDANCE = {
    # Healthcare roles
    "medical_assistant": """
## Medical Assistant Role Focus

Key daily tasks to reference in questions:
- **Rooming patients**: Greeting, taking vitals (BP, temp, pulse, weight), documenting chief complaint
- **Exam room preparation**: Stocking supplies, cleaning, setting up for procedures
- **Charting & Documentation**: Entering data in EMR, accuracy, completeness
- **Clinical observation**: Noticing patient distress, abnormal vitals, communicating to provider
- **Patient communication**: Explaining procedures, providing comfort, answering basic questions
- **Appointment flow**: Managing patient throughput, handling delays, coordination

Common tools/systems: Epic, Cerner, eClinicalWorks, Athenahealth, vital signs equipment
""",
    "registered_nurse": """
## Registered Nurse Role Focus

Key responsibilities to reference:
- **Patient assessment**: Head-to-toe assessment, recognizing deterioration
- **Medication administration**: Five rights, high-alert meds, IV management
- **Care coordination**: Physician communication, handoffs, discharge planning
- **Patient advocacy**: Speaking up for patient needs, family communication
- **Documentation**: Nursing notes, care plans, incident reporting
- **Emergency response**: Rapid response, code situations, critical thinking under pressure

Common contexts: Med-surg, ICU, ED, outpatient, home health, long-term care
""",
    "physician": """
## Physician Role Focus

Key responsibilities:
- **Clinical decision-making**: Differential diagnosis, treatment planning
- **Patient communication**: Informed consent, difficult conversations, shared decision-making
- **Team leadership**: Directing care team, supervising trainees
- **Documentation**: Medical necessity, coding accuracy, legal considerations
- **Quality improvement**: Protocol adherence, outcomes tracking
""",
    # Finance roles
    "financial_analyst": """
## Financial Analyst Role Focus

Key tasks to reference:
- **Financial modeling**: DCF, comparables, scenario analysis
- **Reporting**: Monthly close, variance analysis, management reporting
- **Data analysis**: Large datasets, trend identification, anomaly detection
- **Presentation**: Communicating findings to stakeholders, executive summaries
- **Forecasting**: Budget preparation, revenue projections, assumptions
""",
    "accountant": """
## Accountant Role Focus

Key responsibilities:
- **Month-end close**: Journal entries, reconciliations, accruals
- **Compliance**: GAAP, tax regulations, audit preparation
- **Internal controls**: Segregation of duties, approval workflows
- **Analysis**: Variance explanation, cost analysis, profitability
""",
    # Technology roles
    "software_engineer": """
## Software Engineer Role Focus

Key tasks to reference:
- **Code development**: Feature implementation, bug fixes, refactoring
- **Code review**: Giving and receiving feedback, maintaining standards
- **System design**: Architecture decisions, scalability, trade-offs
- **Debugging**: Production issues, root cause analysis, incident response
- **Collaboration**: Working with PM, design, QA, other engineers
- **Documentation**: Technical specs, runbooks, API documentation
""",
    "data_scientist": """
## Data Scientist Role Focus

Key responsibilities:
- **Model development**: Algorithm selection, feature engineering, validation
- **Data analysis**: Exploratory analysis, statistical testing, visualization
- **Stakeholder communication**: Translating technical findings for business users
- **Production deployment**: Model monitoring, drift detection, retraining
- **Experimentation**: A/B testing, causal inference, hypothesis testing
""",
    "product_manager": """
## Product Manager Role Focus

Key responsibilities:
- **Prioritization**: Roadmap decisions, trade-offs, stakeholder alignment
- **Requirements**: User stories, acceptance criteria, scope definition
- **Cross-functional leadership**: Working with eng, design, marketing, sales
- **User research**: Customer interviews, feedback synthesis, metrics analysis
- **Go-to-market**: Launch planning, communication, success measurement
""",
}

# =============================================================================
# LEVEL CALIBRATION GUIDANCE
# =============================================================================

LEVEL_CALIBRATION = {
    "intern": """
- Assume limited professional experience but some academic/project background
- Focus on learning ability, basic skills, curiosity, and work ethic
- Questions should test fundamentals and potential, not advanced expertise
- Avoid complex judgment calls or policy-level decisions
""",
    "junior": """
- Assume 0-2 years of experience, still building core competencies
- Focus on following procedures, asking for help appropriately, basic execution
- Test ability to handle routine tasks and recognize when to escalate
- Avoid questions requiring independent judgment on complex matters
""",
    "mid": """
- Assume 2-5 years of experience, operates with meaningful independence
- Focus on judgment, prioritization, handling non-routine situations
- Test ability to solve problems without constant supervision
- Avoid senior leadership, policy-setting, or managerial framing
- Candidate should demonstrate ownership of their work area
""",
    "senior": """
- Assume 5-8+ years of experience, deep expertise in domain
- Focus on mentoring others, technical leadership, complex problem-solving
- Test ability to make decisions with incomplete information
- Expect strategic thinking within their area of expertise
- Should demonstrate influence beyond their immediate role
""",
    "staff": """
- Assume 8-12 years, recognized expert who sets standards
- Focus on cross-team impact, technical strategy, organizational influence
- Test ability to drive change and mentor senior ICs
- Expect big-picture thinking with hands-on credibility
""",
    "principal": """
- Assume 12+ years, industry-recognized expertise
- Focus on organization-wide technical direction, innovation
- Test ability to solve novel problems, influence executives
- Expect thought leadership and external representation
""",
    "manager": """
- Focus on people leadership, team performance, hiring/development
- Test ability to balance individual and team needs
- Questions about coaching, feedback, performance management
- May have varying technical depth depending on role
""",
    "director": """
- Focus on multi-team leadership, strategy, executive alignment
- Test ability to drive organizational change, resource allocation
- Questions about vision, stakeholder management, scaling teams
- Balance business acumen with domain expertise
""",
}


class HybridQuestionGenerator:
    """
    Generates questions using a hybrid DB-first, synthetic-fallback approach.

    The generator:
    1. Searches database for relevant questions
    2. Scores relevance of found questions
    3. If relevance < threshold, generates synthetic question
    4. Validates synthetic questions for quality
    5. Can save high-quality synthetics back to database
    """

    def __init__(self, db_connection=None, llm_client=None):
        self.db = db_connection
        self.llm_client = llm_client
        self.knowledge_base = SectorKnowledgeBase()
        self._db_connector = None
        self._guardrail_engine = None
        self._guardrail_rules_cache = {}

    async def _get_db(self):
        """Get or create database connector."""
        if self._db_connector is None:
            from db_connector import get_db
            self._db_connector = get_db()
        return self._db_connector

    async def _get_guardrail_rules(self, sector: str, role: str, level: str) -> str:
        """Get guardrail rules for the given context (with caching)."""
        if not GUARDRAILS_AVAILABLE:
            return ""

        cache_key = f"{sector}:{role}:{level}"
        if cache_key in self._guardrail_rules_cache:
            return self._guardrail_rules_cache[cache_key]

        try:
            if self._guardrail_engine is None:
                self._guardrail_engine = GuardrailEngine()
                await self._guardrail_engine.connect()

            context = GuardrailContext(
                sector_slug=sector,
                role_slug=role,
                level_slug=level
            )
            rules = await self._guardrail_engine.get_interview_generation_prompt_rules(context)
            self._guardrail_rules_cache[cache_key] = rules
            return rules
        except Exception as e:
            print(f"[WARNING] Failed to fetch guardrail rules: {e}")
            return ""

    async def get_question(
        self,
        sector: str,
        role: str,
        level: str,
        category: QuestionCategory,
        competencies: list[str],
        difficulty: int = 3,
        exclude_ids: set[str] | None = None,
    ) -> tuple[SyntheticQuestion, QuestionSource]:
        """
        Get a question - from database if available, synthetic if not.

        Returns:
            Tuple of (question, source) where source indicates origin
        """
        exclude_ids = exclude_ids or set()

        # 1. Search database for relevant questions
        search_result = await self._search_database(
            sector=sector,
            role=role,
            level=level,
            category=category,
            competencies=competencies,
            difficulty=difficulty,
            exclude_ids=exclude_ids,
        )

        # 2. Decide: use DB, enhance, or generate synthetic
        if search_result.recommendation == "use_database":
            # Use best matching database question
            best_q = search_result.found_questions[0]
            return self._db_to_synthetic(best_q, sector, role, level), QuestionSource.DATABASE

        elif search_result.recommendation == "enhance_existing":
            # Enhance a partially relevant question
            base_q = search_result.found_questions[0]
            enhanced = await self._enhance_question(
                base_question=base_q,
                sector=sector,
                role=role,
                level=level,
                competencies=competencies,
            )
            return enhanced, QuestionSource.HYBRID

        else:
            # Generate fully synthetic question
            synthetic = await self._generate_synthetic(
                sector=sector,
                role=role,
                level=level,
                category=category,
                competencies=competencies,
                difficulty=difficulty,
                examples=search_result.found_questions[:3],  # Use as few-shot examples
            )
            return synthetic, QuestionSource.SYNTHETIC

    async def _search_database(
        self,
        sector: str,
        role: str,
        level: str,
        category: QuestionCategory,
        competencies: list[str],
        difficulty: int,
        exclude_ids: set[str],
    ) -> QuestionSearchResult:
        """Search database and score relevance of found questions."""
        # In production, query actual database
        # Mock implementation for now
        found_questions = await self._query_questions(
            sector=sector,
            category=category.value,
            competencies=competencies,
            difficulty_range=(max(1, difficulty - 1), min(5, difficulty + 1)),
            limit=10,
            exclude_ids=exclude_ids,
        )

        if not found_questions:
            return QuestionSearchResult(
                found_questions=[],
                relevance_scores=[],
                best_match_score=0.0,
                recommendation="generate_synthetic",
                reasoning="No questions found in database for this criteria",
            )

        # Score relevance of each question
        relevance_scores = []
        for q in found_questions:
            score = self._calculate_relevance(
                question=q,
                target_sector=sector,
                target_role=role,
                target_level=level,
                target_category=category,
                target_competencies=competencies,
                target_difficulty=difficulty,
            )
            relevance_scores.append(score)

        # Sort by score
        scored_questions = list(zip(found_questions, relevance_scores))
        scored_questions.sort(key=lambda x: x[1].overall_score, reverse=True)

        found_questions = [q for q, _ in scored_questions]
        relevance_scores = [s for _, s in scored_questions]

        best_score = relevance_scores[0].overall_score if relevance_scores else 0.0

        # Determine recommendation
        if best_score >= RELEVANCE_THRESHOLD:
            recommendation = "use_database"
            reasoning = f"Found highly relevant question (score: {best_score:.2f})"
        elif best_score >= ENHANCEMENT_THRESHOLD:
            recommendation = "enhance_existing"
            reasoning = f"Found partially relevant question (score: {best_score:.2f}), will enhance"
        else:
            recommendation = "generate_synthetic"
            reasoning = f"No sufficiently relevant questions (best: {best_score:.2f}), generating synthetic"

        return QuestionSearchResult(
            found_questions=found_questions,
            relevance_scores=relevance_scores,
            best_match_score=best_score,
            recommendation=recommendation,
            reasoning=reasoning,
        )

    def _calculate_relevance(
        self,
        question: dict,
        target_sector: str,
        target_role: str,
        target_level: str,
        target_category: QuestionCategory,
        target_competencies: list[str],
        target_difficulty: int,
    ) -> RelevanceScore:
        """Calculate how relevant a database question is to the request.

        Scoring is designed to prefer sector/role-specific questions over generic ones.
        Generic questions with missing sector/role get lower neutral scores to encourage
        synthetic generation for sector-specific requests.
        """
        # Sector/Industry match (0.20 weight) - increased importance for sector relevance
        q_sector = question.get("sector") or question.get("industry")
        if q_sector:
            sector_match = 1.0 if q_sector.lower() == target_sector.lower() else 0.2
        else:
            # Lower neutral score to penalize generic questions for sector-specific requests
            sector_match = 0.4

        # Role match (0.20 weight) - increased importance
        q_role = question.get("role", "")
        if q_role:
            role_match = 1.0 if q_role.lower() == target_role.lower() else 0.2
        else:
            # Lower neutral score for missing role
            role_match = 0.4

        # Level match (0.10 weight)
        q_level = question.get("level", "")
        level_match = 1.0 if q_level == target_level else (0.5 if not q_level else 0.3)

        # Category match (0.25 weight) - still important but balanced with sector/role
        category_match = 1.0 if question.get("category") == target_category.value else 0.0

        # Competency/Tags match (0.15 weight)
        q_competencies = set(question.get("competencies", []) + question.get("tags", []))
        target_comp_set = set(target_competencies)
        if target_comp_set and q_competencies:
            overlap = len(q_competencies & target_comp_set)
            competency_match = overlap / len(target_comp_set)
        elif not target_competencies:
            competency_match = 0.5  # No specific target
        else:
            competency_match = 0.25  # No match

        # Difficulty match (0.10 weight)
        q_difficulty = question.get("difficulty", 3)
        difficulty_diff = abs(q_difficulty - target_difficulty)
        difficulty_match = 1.0 - (difficulty_diff * 0.25)  # -25% per level difference
        difficulty_match = max(0.2, difficulty_match)  # Floor at 0.2

        # Calculate weighted score - balance sector/role with category
        overall = (
            sector_match * 0.20 +      # 20% sector importance
            role_match * 0.20 +        # 20% role importance
            level_match * 0.10 +       # 10% level
            category_match * 0.25 +    # 25% category
            competency_match * 0.15 +  # 15% competencies
            difficulty_match * 0.10    # 10% difficulty
        )

        return RelevanceScore(
            question_id=question.get("id", ""),
            overall_score=round(overall, 3),
            sector_match=sector_match,
            role_match=role_match,
            level_match=level_match,
            competency_match=competency_match,
            category_match=category_match,
            reasoning=f"Sector:{sector_match:.1f} Role:{role_match:.1f} Cat:{category_match:.1f} Comp:{competency_match:.1f}",
        )

    async def _generate_synthetic(
        self,
        sector: str,
        role: str,
        level: str,
        category: QuestionCategory,
        competencies: list[str],
        difficulty: int,
        examples: list[dict],
    ) -> SyntheticQuestion:
        """Generate a fully synthetic question using LLM."""
        # Get context from knowledge base
        sector_ctx = self.knowledge_base.get_sector(sector)
        level_ctx = self.knowledge_base.get_level(level)

        if not sector_ctx:
            sector_ctx = SectorContext(
                sector_slug=sector,
                sector_name=sector.replace("_", " ").title(),
                description="",
                core_competencies=[],
                common_roles=[],
                industry_terms=[],
                regulatory_considerations=[],
                example_companies=[],
            )

        if not level_ctx:
            level_ctx = self.knowledge_base.get_level("mid")

        # Fetch guardrail rules for this sector/role/level
        guardrail_rules = await self._get_guardrail_rules(sector, role, level)

        # Build the prompt
        prompt = self._build_generation_prompt(
            sector_ctx=sector_ctx,
            role=role,
            level_ctx=level_ctx,
            category=category,
            competencies=competencies,
            difficulty=difficulty,
            examples=examples,
            guardrail_rules=guardrail_rules,
        )

        # Call LLM
        response = await self._call_llm(prompt)

        # Handle LLM failure
        if response is None:
            response = json.dumps({
                "question_text": f"Describe a challenging situation you encountered in your {role.replace('_', ' ')} role and how you resolved it?",
                "category": category.value,
                "difficulty": difficulty,
                "competencies": competencies[:2] if competencies else ["problem_solving"],
                "generation_confidence": 0.5,
                "generation_reasoning": "Fallback due to LLM error",
            })

        # Parse response
        synthetic = self._parse_synthetic_response(response, sector, role, level)

        # Validate
        synthetic.is_validated = self._validate_synthetic(synthetic, sector_ctx, competencies)

        return synthetic

    def _build_generation_prompt(
        self,
        sector_ctx: SectorContext,
        role: str,
        level_ctx: LevelContext,
        category: QuestionCategory,
        competencies: list[str],
        difficulty: int,
        examples: list[dict],
        guardrail_rules: str = "",
    ) -> str:
        """Build the generation prompt with full context and guardrail rules."""
        # Format sector competencies
        sector_competencies = "\n".join(
            f"- {c['name']}: {c['description']}"
            for c in sector_ctx.core_competencies
        )

        # Format example questions
        example_text = ""
        for i, ex in enumerate(examples[:3], 1):
            example_text += f"""
Example {i}:
- Question: {ex.get('question_text', 'N/A')}
- Category: {ex.get('category', 'N/A')}
- Difficulty: {ex.get('difficulty', 'N/A')}/5
"""

        # Get category guidelines
        guidelines = CATEGORY_GUIDELINES.get(category.value, "")
        guidelines = guidelines.format(
            level_name=level_ctx.level_name,
            expected_depth=level_ctx.expected_depth,
        )

        # Get sector-specific guidance
        sector_guidance = SECTOR_SPECIFIC_GUIDANCE.get(
            sector_ctx.sector_slug,
            f"Use appropriate terminology and realistic scenarios for the {sector_ctx.sector_name} sector."
        )

        # Get role-specific guidance
        role_slug = role.lower().replace(" ", "_")
        role_guidance = ROLE_SPECIFIC_GUIDANCE.get(
            role_slug,
            f"Focus on realistic tasks and responsibilities for a {role.replace('_', ' ').title()} in {sector_ctx.sector_name}."
        )

        # Get level calibration
        level_calibration = LEVEL_CALIBRATION.get(
            level_ctx.level_slug,
            f"Calibrate question difficulty for {level_ctx.level_name} level ({level_ctx.years_experience} experience)."
        )

        # Format guardrail rules section
        guardrail_section = ""
        if guardrail_rules:
            guardrail_section = f"""
{guardrail_rules}

## CRITICAL: These guardrail rules are MANDATORY. The question MUST comply with all sector/role requirements above.
"""

        return SYNTHETIC_QUESTION_PROMPT.format(
            sector_name=sector_ctx.sector_name,
            sector_description=sector_ctx.description,
            role_name=role.replace("_", " ").title(),
            role_responsibilities="Based on sector standards",
            level_name=level_ctx.level_name,
            years_experience=level_ctx.years_experience,
            expected_depth=level_ctx.expected_depth,
            decision_scope=level_ctx.decision_scope,
            category=category.value,
            target_competencies=", ".join(competencies),
            difficulty=difficulty,
            sector_competencies=sector_competencies or "Standard competencies for this sector",
            industry_terms=", ".join(sector_ctx.industry_terms[:10]) or "Standard industry terminology",
            regulatory_considerations=", ".join(sector_ctx.regulatory_considerations) or "Standard regulations",
            sector_specific_guidance=sector_guidance,
            role_specific_guidance=role_guidance,
            level_calibration=level_calibration,
            example_questions=example_text or "No examples available - generate original question",
            category_guidelines=guidelines,
            guardrail_rules=guardrail_section,
        )

    def _get_llm_client(self):
        """Get or create OpenAI client."""
        if self.llm_client:
            return self.llm_client

        # Auto-initialize if API key is available
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from openai import OpenAI
                self.llm_client = OpenAI(api_key=api_key)
                return self.llm_client
            except ImportError:
                pass

        return None

    async def _call_llm(self, prompt: str) -> str:
        """Call the LLM for generation."""
        client = self._get_llm_client()

        if client:
            # Use OpenAI client (synchronous call wrapped in executor)
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: client.chat.completions.create(
                        model="gpt-4o-mini",  # Use faster, cheaper model for generation
                        messages=[
                            {"role": "system", "content": "You are an expert interview designer creating highly realistic, role-native interview questions. Generate questions that feel authentic to someone who actually works in the specified field. Always respond with valid JSON."},
                            {"role": "user", "content": prompt},
                        ],
                        temperature=0.7,
                        max_tokens=2000,
                        response_format={"type": "json_object"},
                    )
                )
                return response.choices[0].message.content
            except Exception as e:
                print(f"[ERROR] LLM call failed: {e}")
                return None
        else:
            # Mock response for testing (no API key)
            return json.dumps({
                "question_text": "Tell me about a time when you had to navigate a complex technical challenge while balancing stakeholder expectations?",
                "context": None,
                "category": "behavioral",
                "difficulty": 3,
                "competencies": ["problem_solving", "communication"],
                "ideal_answer_elements": [
                    "Clear description of the technical challenge",
                    "Stakeholder management approach",
                    "Problem-solving methodology",
                    "Outcome and lessons learned",
                ],
                "what_interviewer_looks_for": "Looking for evidence of technical depth combined with soft skills. Strong answers show systematic problem-solving while managing relationships.",
                "followup_questions": [
                    "What would you do differently?",
                    "How did you prioritize competing demands?",
                ],
                "probe_questions": [
                    "Can you be more specific about the technical details?",
                    "How did stakeholders respond?",
                ],
                "red_flags": [
                    "Blaming others for challenges",
                    "Vague or generic answers",
                    "No specific example provided",
                ],
                "scoring_rubric": [
                    {
                        "dimension": "relevance",
                        "weight": 1.0,
                        "score_1_description": "Off-topic or no example provided",
                        "score_3_description": "Relevant example with basic details",
                        "score_5_description": "Highly relevant, detailed example with clear learnings",
                        "positive_signals": ["specific metrics", "clear timeline"],
                        "red_flags": ["hypothetical answer", "no concrete example"],
                    }
                ],
                "generation_confidence": 0.9,
                "generation_reasoning": "Generated behavioral question targeting problem-solving and communication competencies at mid-level difficulty.",
            })

    def _parse_synthetic_response(
        self, response: str, sector: str, role: str, level: str
    ) -> SyntheticQuestion:
        """Parse LLM response into SyntheticQuestion."""
        try:
            # Extract JSON
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            data = json.loads(response.strip())
        except (json.JSONDecodeError, IndexError) as e:
            print(f"[WARNING] Failed to parse LLM response: {e}")
            print(f"[DEBUG] Response was: {response[:500] if response else 'EMPTY'}...")
            # Return fallback question
            data = {
                "question_text": f"Describe a challenging situation you faced in your role as a {role.replace('_', ' ')} and how you handled it?",
                "category": "behavioral",
                "difficulty": 3,
                "competencies": ["problem_solving"],
                "generation_confidence": 0.5,
                "generation_reasoning": "Fallback question due to parsing error",
            }

        # Parse scoring rubric
        rubric_elements = []
        for r in data.get("scoring_rubric", []):
            rubric_elements.append(ScoringRubricElement(
                dimension=r.get("dimension", "relevance"),
                weight=r.get("weight", 1.0),
                score_1_description=r.get("score_1_description", ""),
                score_3_description=r.get("score_3_description", ""),
                score_5_description=r.get("score_5_description", ""),
                positive_signals=r.get("positive_signals", []),
                red_flags=r.get("red_flags", []),
            ))

        return SyntheticQuestion(
            id=str(uuid.uuid4()),
            question_text=data.get("question_text", ""),
            category=QuestionCategory(data.get("category", "behavioral")),
            difficulty=data.get("difficulty", 3),
            competencies=data.get("competencies", []),
            context=data.get("context"),
            ideal_answer_elements=data.get("ideal_answer_elements", []),
            what_interviewer_looks_for=data.get("what_interviewer_looks_for", ""),
            followup_questions=data.get("followup_questions", []),
            probe_questions=data.get("probe_questions", []),
            red_flags=data.get("red_flags", []),
            scoring_rubric=rubric_elements,
            source=QuestionSource.SYNTHETIC,
            sector_slug=sector,
            role_slug=role,
            level_slug=level,
            generation_confidence=data.get("generation_confidence", 0.8),
            generation_reasoning=data.get("generation_reasoning", ""),
        )

    def _validate_synthetic(
        self,
        question: SyntheticQuestion,
        sector_ctx: SectorContext,
        target_competencies: list[str],
    ) -> bool:
        """Validate a synthetic question for quality."""
        # Check question text length
        if len(question.question_text) < 20:
            return False

        # Check question text ends with question mark
        if not question.question_text.strip().endswith("?"):
            return False

        # Check has ideal answer elements
        if len(question.ideal_answer_elements) < 2:
            return False

        # Check has followups
        if len(question.followup_questions) < 1:
            return False

        # Check competency coverage
        if not any(c in target_competencies for c in question.competencies):
            return False

        # Check generation confidence
        if question.generation_confidence < 0.7:
            return False

        return True

    async def _enhance_question(
        self,
        base_question: dict,
        sector: str,
        role: str,
        level: str,
        competencies: list[str],
    ) -> SyntheticQuestion:
        """Enhance a partially relevant database question."""
        # Start with database question
        synthetic = self._db_to_synthetic(base_question, sector, role, level)

        # Get sector context
        sector_ctx = self.knowledge_base.get_sector(sector)

        # Build enhancement prompt
        prompt = f"""# Enhance Interview Question

Enhance this existing interview question to be more relevant for:
- Sector: {sector}
- Role: {role}
- Level: {level}
- Target Competencies: {', '.join(competencies)}

## Original Question
{base_question.get('question_text', '')}

## Enhancement Requirements
1. Keep the core structure but make it more specific to {sector} sector
2. Add sector-specific terminology if appropriate
3. Adjust difficulty for {level} level
4. Ensure it tests: {', '.join(competencies)}

## Output
Return enhanced question in JSON format with same structure as original.
"""

        response = await self._call_llm(prompt)
        enhanced = self._parse_synthetic_response(response, sector, role, level)
        enhanced.source = QuestionSource.HYBRID
        enhanced.id = base_question.get("id", str(uuid.uuid4()))  # Keep original ID if enhancing

        return enhanced

    def _db_to_synthetic(
        self, db_question: dict, sector: str, role: str, level: str
    ) -> SyntheticQuestion:
        """Convert a database question to SyntheticQuestion format."""
        return SyntheticQuestion(
            id=db_question.get("id", str(uuid.uuid4())),
            question_text=db_question.get("question_text", db_question.get("text", "")),
            category=QuestionCategory(db_question.get("category", "behavioral")),
            difficulty=db_question.get("difficulty", 3),
            competencies=db_question.get("competencies", db_question.get("tags", [])),
            context=db_question.get("context"),
            ideal_answer_elements=db_question.get("ideal_answer_elements", []),
            what_interviewer_looks_for=db_question.get("what_interviewer_looks_for", ""),
            followup_questions=db_question.get("followups", db_question.get("follow_up_questions", [])),
            probe_questions=db_question.get("probe_questions", []),
            red_flags=db_question.get("red_flags", []),
            source=QuestionSource.DATABASE,
            sector_slug=sector,
            role_slug=role,
            level_slug=level,
            is_validated=True,  # DB questions are pre-validated
        )

    async def _query_questions(
        self,
        sector: str,
        category: str,
        competencies: list[str],
        difficulty_range: tuple[int, int],
        limit: int,
        exclude_ids: set[str],
    ) -> list[dict]:
        """Query database for questions matching criteria."""
        try:
            db = await self._get_db()

            # First, search by category (most important) without industry filter
            # Since most questions don't have industry set
            db_questions = await db.search_questions(
                category=category,
                difficulty_min=difficulty_range[0],
                difficulty_max=difficulty_range[1],
                exclude_ids=exclude_ids if exclude_ids else None,
                limit=limit * 3,  # Get more to have variety
            )

            # Convert DBQuestion to dict format
            results = []
            for q in db_questions[:limit]:
                results.append({
                    "id": q.id,
                    "question_text": q.question_text,
                    "text": q.question_text,
                    "category": q.category,
                    "difficulty": q.difficulty,
                    "competencies": [q.competency] if q.competency else [],
                    "tags": q.tags or [],
                    "sector": q.industry,
                    "industry": q.industry,
                    "context": q.context,
                    "followups": q.follow_up_questions,
                    "follow_up_questions": q.follow_up_questions,
                    "probe_questions": q.probe_questions,
                    "ideal_answer_elements": q.ideal_answer_elements,
                    "what_interviewer_looks_for": q.what_interviewer_looks_for,
                    "red_flags": q.red_flags,
                })

            return results

        except Exception as e:
            print(f"[HybridGenerator] Database query failed: {e}")
            # Return empty list - will trigger synthetic generation
            return []

    async def save_synthetic_to_db(self, question: SyntheticQuestion) -> bool:
        """Save a high-quality synthetic question to database for future use."""
        if not question.is_validated:
            return False

        if question.generation_confidence < 0.85:
            return False

        try:
            db = await self._get_db()

            # Map sector slug to industry name
            industry_name = question.sector_slug.replace("_", " ").title() if question.sector_slug else None

            question_id = await db.insert_question(
                question_text=question.question_text,
                category=question.category.value,
                difficulty=question.difficulty,
                industry=industry_name,
                competency=question.competencies[0] if question.competencies else None,
                tags=question.competencies,
                context=question.context,
                follow_up_questions=question.followup_questions,
                ideal_answer_elements=question.ideal_answer_elements,
                what_interviewer_looks_for=question.what_interviewer_looks_for,
                red_flags=question.red_flags,
                source="synthetic",
            )

            print(f"[HybridGenerator] Saved synthetic question to database: {question_id}")
            return True

        except Exception as e:
            print(f"[HybridGenerator] Failed to save synthetic question: {e}")
            return False


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

async def generate_question_for_context(
    sector: str,
    role: str,
    level: str,
    category: str = "behavioral",
    competencies: list[str] | None = None,
    difficulty: int = 3,
) -> SyntheticQuestion:
    """
    Convenience function to generate a single question.

    Usage:
        question = await generate_question_for_context(
            sector="healthcare",
            role="registered_nurse",
            level="senior",
            category="situational",
            competencies=["patient_care", "crisis_response"],
            difficulty=4,
        )
    """
    generator = HybridQuestionGenerator()

    question, source = await generator.get_question(
        sector=sector,
        role=role,
        level=level,
        category=QuestionCategory(category),
        competencies=competencies or ["communication", "problem_solving"],
        difficulty=difficulty,
    )

    return question


async def generate_interview_script(
    sector: str,
    role: str,
    level: str,
    question_count: int = 12,
    focus_competencies: list[str] | None = None,
) -> list[SyntheticQuestion]:
    """
    Generate a complete interview script with hybrid questions.

    Returns list of questions in interview order (warmup -> core -> depth -> wrapup).
    """
    generator = HybridQuestionGenerator()
    questions = []
    used_ids = set()

    # Calculate distribution
    warmup_count = max(1, int(question_count * 0.15))
    core_count = int(question_count * 0.50)
    depth_count = int(question_count * 0.25)
    wrapup_count = question_count - warmup_count - core_count - depth_count

    # Warmup: easy general/behavioral
    for _ in range(warmup_count):
        q, _ = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=QuestionCategory.GENERAL,
            competencies=["communication"],
            difficulty=2,
            exclude_ids=used_ids,
        )
        questions.append(q)
        used_ids.add(q.id)

    # Core: mix of categories
    categories = [QuestionCategory.TECHNICAL, QuestionCategory.BEHAVIORAL, QuestionCategory.SITUATIONAL]
    for i in range(core_count):
        cat = categories[i % len(categories)]
        comps = focus_competencies[:2] if focus_competencies else ["problem_solving", "communication"]

        q, _ = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=cat,
            competencies=comps,
            difficulty=3,
            exclude_ids=used_ids,
        )
        questions.append(q)
        used_ids.add(q.id)

    # Depth: harder situational/technical
    for _ in range(depth_count):
        q, _ = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=QuestionCategory.SITUATIONAL,
            competencies=focus_competencies or ["leadership", "problem_solving"],
            difficulty=4,
            exclude_ids=used_ids,
        )
        questions.append(q)
        used_ids.add(q.id)

    # Wrapup: general
    for _ in range(wrapup_count):
        q, _ = await generator.get_question(
            sector=sector,
            role=role,
            level=level,
            category=QuestionCategory.GENERAL,
            competencies=["communication"],
            difficulty=2,
            exclude_ids=used_ids,
        )
        questions.append(q)
        used_ids.add(q.id)

    return questions


if __name__ == "__main__":
    async def demo():
        print("=== Hybrid Question Generator Demo ===\n")

        # Generate a single question
        print("--- Generating Healthcare Question ---")
        question = await generate_question_for_context(
            sector="healthcare",
            role="registered_nurse",
            level="senior",
            category="situational",
            competencies=["patient_care", "crisis_response"],
            difficulty=4,
        )

        print(f"Question: {question.question_text}")
        print(f"Category: {question.category.value}")
        print(f"Difficulty: {question.difficulty}/5")
        print(f"Competencies: {question.competencies}")
        print(f"Source: {question.source.value}")
        print(f"Confidence: {question.generation_confidence}")
        print(f"\nIdeal Answer Elements:")
        for elem in question.ideal_answer_elements:
            print(f"  - {elem}")
        print(f"\nFollowups:")
        for fu in question.followup_questions:
            print(f"  - {fu}")

        print("\n--- Generating Full Interview Script ---")
        script = await generate_interview_script(
            sector="technology",
            role="software_engineer",
            level="senior",
            question_count=6,
            focus_competencies=["system_design", "leadership"],
        )

        print(f"\nGenerated {len(script)} questions:")
        for i, q in enumerate(script, 1):
            print(f"\n{i}. [{q.category.value}] {q.question_text[:80]}...")
            print(f"   Difficulty: {q.difficulty}/5 | Source: {q.source.value}")

    asyncio.run(demo())
