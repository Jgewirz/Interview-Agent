-- Migration 013: LLM Guardrail Rules System
-- Ensures sector-specific and role-specific interview generation and evaluation

-- ============================================================================
-- SECTORS/INDUSTRIES TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS sectors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,

    -- Sector characteristics
    formality_level TEXT CHECK (formality_level IN ('casual', 'professional', 'formal', 'highly_formal')),
    communication_style TEXT CHECK (communication_style IN ('direct', 'collaborative', 'consultative', 'analytical')),
    decision_speed TEXT CHECK (decision_speed IN ('fast_paced', 'moderate', 'deliberate', 'consensus_driven')),

    -- Interview focus areas for this sector
    primary_competencies TEXT[] DEFAULT '{}',  -- e.g., ['problem_solving', 'client_management']
    critical_knowledge_areas TEXT[] DEFAULT '{}',  -- e.g., ['regulations', 'market_dynamics']

    -- Metadata
    display_order INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INTERVIEW GENERATION GUARDRAILS
-- ============================================================================
CREATE TABLE IF NOT EXISTS interview_guardrails (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Scope (which interviews this applies to)
    sector_slug TEXT,  -- NULL = all sectors
    role_slug TEXT,    -- NULL = all roles
    level_slug TEXT,   -- NULL = all levels

    -- Rule definition
    rule_type TEXT NOT NULL CHECK (rule_type IN (
        'required_category',      -- Must include X% of this category
        'required_competency',    -- Must test this competency
        'required_topic',         -- Must include questions on this topic
        'forbidden_topic',        -- Must NOT include questions on this topic
        'difficulty_range',       -- Difficulty must be within range
        'category_cap',           -- Category cannot exceed X%
        'minimum_questions',      -- Minimum questions of a type
        'required_followup',      -- Must have followup for certain categories
        'time_allocation',        -- Time budget for sections
        'sequence_rule'           -- Question ordering requirements
    )),

    -- Rule parameters (JSONB for flexibility)
    rule_config JSONB NOT NULL,
    -- Examples:
    -- required_category: {"category": "situational", "min_percentage": 30}
    -- required_competency: {"competency": "client_management", "min_count": 2}
    -- forbidden_topic: {"tags": ["internal_only", "deprecated"]}
    -- difficulty_range: {"min": 3, "max": 5}
    -- time_allocation: {"section": "depth", "min_percentage": 20, "max_percentage": 30}

    -- Rule metadata
    rule_name TEXT NOT NULL,
    rule_description TEXT,
    violation_message TEXT NOT NULL,  -- Message to show when violated
    severity TEXT NOT NULL CHECK (severity IN ('error', 'warning', 'info')),

    -- Priority (lower = higher priority, checked first)
    priority INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT true,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Ensure unique rule per scope
    UNIQUE(sector_slug, role_slug, level_slug, rule_type, rule_name)
);

-- ============================================================================
-- EVALUATION/SCORING GUARDRAILS
-- ============================================================================
CREATE TABLE IF NOT EXISTS evaluation_guardrails (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Scope
    sector_slug TEXT,
    role_slug TEXT,
    level_slug TEXT,
    question_category TEXT,  -- behavioral, technical, situational, general

    -- Evaluation requirements
    rule_type TEXT NOT NULL CHECK (rule_type IN (
        'required_dimension',     -- Must score on this dimension
        'dimension_weight',       -- Override weight for dimension
        'minimum_evidence',       -- Minimum evidence quotes required
        'required_signal',        -- Must look for specific signals
        'scoring_threshold',      -- Minimum score expectations
        'red_flag_mandatory',     -- These red flags MUST be checked
        'competency_mapping',     -- Map question to specific competencies
        'response_length',        -- Expected response length/depth
        'sector_terminology'      -- Must use sector-specific terminology
    )),

    -- Rule configuration
    rule_config JSONB NOT NULL,
    -- Examples:
    -- required_dimension: {"dimension": "technical_accuracy", "weight": 1.5}
    -- required_signal: {"signals": ["specific metrics", "quantified impact"]}
    -- red_flag_mandatory: {"flags": ["no_examples", "vague_answers", "blame_shifting"]}
    -- sector_terminology: {"terms": ["ROI", "pipeline", "stakeholder"], "min_count": 2}

    -- Rule metadata
    rule_name TEXT NOT NULL,
    rule_description TEXT,
    violation_message TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('error', 'warning', 'info')),

    priority INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT true,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(sector_slug, role_slug, level_slug, question_category, rule_type, rule_name)
);

-- ============================================================================
-- SECTOR-SPECIFIC SCORING SIGNALS
-- ============================================================================
CREATE TABLE IF NOT EXISTS sector_scoring_signals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    sector_slug TEXT NOT NULL,
    role_slug TEXT,  -- NULL = all roles in sector

    -- Signal type
    signal_type TEXT NOT NULL CHECK (signal_type IN (
        'positive',     -- Good indicator
        'negative',     -- Red flag
        'neutral',      -- Context-dependent
        'required'      -- Must be present for passing score
    )),

    -- Signal definition
    dimension_slug TEXT NOT NULL,  -- Which scoring dimension
    signal_text TEXT NOT NULL,     -- What to look for
    signal_weight DECIMAL(3,2) DEFAULT 1.0,  -- Importance multiplier

    -- Context
    applies_to_categories TEXT[] DEFAULT '{}',  -- Empty = all categories
    min_level TEXT,  -- Only for this level and above

    -- Examples for evaluator
    example_good TEXT,   -- Example of good demonstration
    example_poor TEXT,   -- Example of poor demonstration

    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- ROLE-SPECIFIC COMPETENCY REQUIREMENTS
-- ============================================================================
CREATE TABLE IF NOT EXISTS role_competency_requirements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    role_slug TEXT NOT NULL,
    level_slug TEXT NOT NULL,
    sector_slug TEXT,  -- NULL = all sectors

    competency_slug TEXT NOT NULL,

    -- Requirements
    is_required BOOLEAN DEFAULT false,      -- Must be tested
    minimum_score DECIMAL(2,1) DEFAULT 3.0, -- Minimum passing score
    weight DECIMAL(3,2) DEFAULT 1.0,        -- Weight in overall score

    -- Level-specific expectations
    expected_depth TEXT,  -- What depth of answer expected
    must_have_elements TEXT[],  -- Required elements in response
    nice_to_have_elements TEXT[],  -- Bonus elements

    -- Context
    assessment_notes TEXT,  -- How to assess for this role/level

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(role_slug, level_slug, sector_slug, competency_slug)
);

-- ============================================================================
-- GUARDRAIL VIOLATION LOG
-- ============================================================================
CREATE TABLE IF NOT EXISTS guardrail_violations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Context
    session_id UUID,  -- Which interview session
    evaluation_id UUID,  -- Which evaluation (if scoring guardrail)

    -- Violation details
    guardrail_id UUID NOT NULL,
    guardrail_type TEXT NOT NULL CHECK (guardrail_type IN ('interview', 'evaluation')),
    rule_type TEXT NOT NULL,
    rule_name TEXT NOT NULL,

    -- What happened
    violation_details JSONB NOT NULL,
    severity TEXT NOT NULL,

    -- Resolution
    was_blocked BOOLEAN DEFAULT false,  -- Did this block the operation?
    resolution TEXT,  -- How was it resolved?

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- INDEXES
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_sectors_slug ON sectors(slug);
CREATE INDEX IF NOT EXISTS idx_interview_guardrails_scope ON interview_guardrails(sector_slug, role_slug, level_slug);
CREATE INDEX IF NOT EXISTS idx_interview_guardrails_active ON interview_guardrails(is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_evaluation_guardrails_scope ON evaluation_guardrails(sector_slug, role_slug, level_slug, question_category);
CREATE INDEX IF NOT EXISTS idx_sector_signals_sector ON sector_scoring_signals(sector_slug, role_slug);
CREATE INDEX IF NOT EXISTS idx_role_competencies_role ON role_competency_requirements(role_slug, level_slug);
CREATE INDEX IF NOT EXISTS idx_guardrail_violations_session ON guardrail_violations(session_id);

-- ============================================================================
-- SEED DATA: SECTORS
-- ============================================================================
INSERT INTO sectors (slug, name, description, formality_level, communication_style, decision_speed, primary_competencies, critical_knowledge_areas) VALUES
('technology', 'Technology/Software', 'Software development, IT, tech startups', 'professional', 'direct', 'fast_paced',
 ARRAY['problem_solving', 'technical_expertise', 'system_design', 'collaboration'],
 ARRAY['algorithms', 'system_architecture', 'agile_methodology', 'cloud_computing']),

('finance', 'Finance/Banking', 'Investment banking, asset management, fintech', 'formal', 'analytical', 'moderate',
 ARRAY['analytical_thinking', 'attention_to_detail', 'risk_assessment', 'client_management'],
 ARRAY['financial_modeling', 'regulations', 'market_dynamics', 'valuation']),

('consulting', 'Management Consulting', 'Strategy, operations, management consulting', 'formal', 'consultative', 'deliberate',
 ARRAY['problem_solving', 'communication', 'client_management', 'leadership'],
 ARRAY['frameworks', 'case_methodology', 'stakeholder_management', 'industry_analysis']),

('healthcare', 'Healthcare/Biotech', 'Healthcare, pharmaceuticals, biotech', 'highly_formal', 'collaborative', 'consensus_driven',
 ARRAY['attention_to_detail', 'compliance', 'patient_focus', 'scientific_rigor'],
 ARRAY['regulations', 'clinical_trials', 'patient_safety', 'medical_terminology']),

('sales', 'Sales/Business Development', 'B2B sales, account management, partnerships', 'professional', 'direct', 'fast_paced',
 ARRAY['persuasion', 'relationship_building', 'negotiation', 'resilience'],
 ARRAY['sales_methodology', 'pipeline_management', 'customer_success', 'market_positioning']),

('marketing', 'Marketing/Growth', 'Digital marketing, brand, growth', 'casual', 'collaborative', 'fast_paced',
 ARRAY['creativity', 'data_analysis', 'communication', 'strategic_thinking'],
 ARRAY['digital_channels', 'analytics', 'brand_strategy', 'customer_acquisition']),

('operations', 'Operations/Supply Chain', 'Operations, logistics, supply chain', 'professional', 'analytical', 'moderate',
 ARRAY['process_optimization', 'analytical_thinking', 'project_management', 'problem_solving'],
 ARRAY['supply_chain', 'logistics', 'process_improvement', 'vendor_management']),

('legal', 'Legal', 'Corporate law, compliance, legal services', 'highly_formal', 'analytical', 'deliberate',
 ARRAY['attention_to_detail', 'analytical_thinking', 'communication', 'integrity'],
 ARRAY['contract_law', 'compliance', 'regulatory_frameworks', 'risk_management']),

('hr', 'Human Resources', 'HR, talent acquisition, people operations', 'professional', 'collaborative', 'moderate',
 ARRAY['empathy', 'communication', 'conflict_resolution', 'strategic_thinking'],
 ARRAY['employment_law', 'talent_management', 'organizational_design', 'compensation'])

ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    formality_level = EXCLUDED.formality_level,
    communication_style = EXCLUDED.communication_style,
    decision_speed = EXCLUDED.decision_speed,
    primary_competencies = EXCLUDED.primary_competencies,
    critical_knowledge_areas = EXCLUDED.critical_knowledge_areas;

-- ============================================================================
-- SEED DATA: UNIVERSAL INTERVIEW GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

-- Universal rules (NULL = applies to all)
(NULL, NULL, NULL, 'required_category',
 '{"category": "behavioral", "min_percentage": 10}',
 'minimum_behavioral', 'All interviews must include behavioral questions',
 'Interview must include at least 10% behavioral questions to assess past experience and soft skills', 'error', 10),

(NULL, NULL, NULL, 'required_category',
 '{"category": "situational", "min_percentage": 15}',
 'minimum_situational', 'All interviews must include situational questions',
 'Interview must include at least 15% situational questions to assess problem-solving approach', 'error', 10),

(NULL, NULL, NULL, 'category_cap',
 '{"category": "general", "max_percentage": 20}',
 'cap_general', 'General questions should not dominate',
 'General/motivation questions should not exceed 20% of the interview', 'warning', 50),

(NULL, NULL, NULL, 'required_followup',
 '{"categories": ["behavioral", "situational"], "min_followups": 1}',
 'followup_for_stories', 'Story-based questions need followups',
 'Behavioral and situational questions should have at least 1 follow-up to probe depth', 'warning', 60),

(NULL, NULL, NULL, 'time_allocation',
 '{"section": "warmup", "min_percentage": 5, "max_percentage": 15}',
 'warmup_time', 'Warmup should be brief but present',
 'Warmup section should be 5-15% of interview to build rapport without wasting time', 'warning', 70),

(NULL, NULL, NULL, 'sequence_rule',
 '{"rule": "difficulty_progression", "direction": "ascending", "exception_sections": ["wrapup"]}',
 'difficulty_progression', 'Questions should progress in difficulty',
 'Interview difficulty should generally increase through core and depth sections', 'info', 80)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: TECHNOLOGY SECTOR GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

('technology', 'software_eng', NULL, 'required_category',
 '{"category": "technical", "min_percentage": 35}',
 'tech_minimum_technical', 'Software engineering requires technical depth',
 'Software engineering interviews must include at least 35% technical questions', 'error', 5),

('technology', 'software_eng', 'senior', 'required_competency',
 '{"competency": "system_design", "min_count": 2}',
 'senior_system_design', 'Senior engineers must demonstrate system design',
 'Senior software engineer interviews must include at least 2 system design questions', 'error', 5),

('technology', 'software_eng', 'senior', 'required_competency',
 '{"competency": "leadership", "min_count": 1}',
 'senior_leadership', 'Senior engineers must show leadership',
 'Senior software engineer interviews must include leadership assessment', 'warning', 20),

('technology', 'software_eng', 'staff', 'difficulty_range',
 '{"min": 4, "max": 5}',
 'staff_difficulty', 'Staff level requires highest difficulty',
 'Staff engineer questions should be difficulty 4-5 to assess senior technical judgment', 'error', 5),

('technology', 'pm', NULL, 'required_competency',
 '{"competency": "product_sense", "min_count": 2}',
 'pm_product_sense', 'PMs must demonstrate product thinking',
 'Product manager interviews must assess product sense with at least 2 questions', 'error', 5),

('technology', 'pm', NULL, 'required_category',
 '{"category": "situational", "min_percentage": 40}',
 'pm_situational', 'PMs need heavy situational assessment',
 'PM interviews should be at least 40% situational to assess decision-making', 'error', 10),

('technology', 'data_scientist', NULL, 'required_competency',
 '{"competency": "analytical_thinking", "min_count": 2}',
 'ds_analytical', 'Data scientists must show analytical rigor',
 'Data science interviews must include analytical thinking assessment', 'error', 5)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: FINANCE SECTOR GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

('finance', NULL, NULL, 'required_competency',
 '{"competency": "attention_to_detail", "min_count": 1}',
 'finance_attention_detail', 'Finance requires attention to detail assessment',
 'Finance interviews must assess attention to detail', 'error', 5),

('finance', NULL, NULL, 'required_competency',
 '{"competency": "analytical_thinking", "min_count": 2}',
 'finance_analytical', 'Finance requires strong analytical assessment',
 'Finance interviews must include at least 2 analytical thinking questions', 'error', 5),

('finance', NULL, NULL, 'required_topic',
 '{"tags": ["ethics", "integrity", "compliance"], "min_count": 1}',
 'finance_ethics', 'Finance must assess ethical judgment',
 'Finance interviews must include ethics/integrity assessment due to regulatory requirements', 'error', 10),

('finance', NULL, 'senior', 'required_competency',
 '{"competency": "risk_assessment", "min_count": 1}',
 'senior_finance_risk', 'Senior finance roles need risk assessment',
 'Senior finance interviews must assess risk evaluation capabilities', 'error', 5)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: CONSULTING SECTOR GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

('consulting', NULL, NULL, 'required_competency',
 '{"competency": "communication", "min_count": 2}',
 'consulting_communication', 'Consulting requires communication excellence',
 'Consulting interviews must heavily assess communication skills', 'error', 5),

('consulting', NULL, NULL, 'required_competency',
 '{"competency": "problem_solving", "min_count": 2}',
 'consulting_problem_solving', 'Consulting is fundamentally problem solving',
 'Consulting interviews must assess structured problem solving', 'error', 5),

('consulting', NULL, NULL, 'required_category',
 '{"category": "situational", "min_percentage": 40}',
 'consulting_situational', 'Consulting needs heavy case-style assessment',
 'Consulting interviews should be at least 40% situational/case-style questions', 'error', 10),

('consulting', NULL, 'senior', 'required_competency',
 '{"competency": "client_management", "min_count": 2}',
 'senior_consulting_client', 'Senior consultants must manage clients',
 'Senior consulting interviews must assess client relationship management', 'error', 5)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: SALES SECTOR GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

('sales', NULL, NULL, 'required_competency',
 '{"competency": "persuasion", "min_count": 2}',
 'sales_persuasion', 'Sales requires persuasion assessment',
 'Sales interviews must assess persuasion and influence abilities', 'error', 5),

('sales', NULL, NULL, 'required_competency',
 '{"competency": "resilience", "min_count": 1}',
 'sales_resilience', 'Sales requires resilience assessment',
 'Sales interviews must assess ability to handle rejection and persist', 'error', 10),

('sales', NULL, NULL, 'required_category',
 '{"category": "situational", "min_percentage": 50}',
 'sales_situational', 'Sales needs roleplay-heavy assessment',
 'Sales interviews should be at least 50% situational/roleplay questions', 'error', 5),

('sales', 'sdr', NULL, 'required_topic',
 '{"tags": ["cold_calling", "objection_handling", "prospecting"], "min_count": 2}',
 'sdr_core_skills', 'SDRs need prospecting skills assessment',
 'SDR interviews must assess core prospecting and objection handling skills', 'error', 5),

('sales', 'ae', 'senior', 'required_competency',
 '{"competency": "negotiation", "min_count": 2}',
 'senior_ae_negotiation', 'Senior AEs must demonstrate negotiation',
 'Senior account executive interviews must assess advanced negotiation skills', 'error', 5)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: EVALUATION GUARDRAILS
-- ============================================================================
INSERT INTO evaluation_guardrails (sector_slug, role_slug, level_slug, question_category, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

-- Universal evaluation rules
(NULL, NULL, NULL, NULL, 'minimum_evidence',
 '{"min_quotes": 1}',
 'evidence_required', 'All scores must cite evidence',
 'Every score must include at least one direct quote from the response as evidence', 'error', 5),

(NULL, NULL, NULL, 'behavioral', 'required_signal',
 '{"signals": ["specific_example", "quantified_impact", "clear_role"], "min_count": 2}',
 'behavioral_specificity', 'Behavioral answers need specifics',
 'Behavioral responses must include specific examples with clear role and impact', 'error', 10),

(NULL, NULL, NULL, 'situational', 'required_signal',
 '{"signals": ["structured_approach", "stakeholder_consideration", "outcome_focus"], "min_count": 2}',
 'situational_structure', 'Situational answers need structure',
 'Situational responses must show structured thinking and stakeholder awareness', 'error', 10),

(NULL, NULL, 'senior', NULL, 'scoring_threshold',
 '{"dimension": "depth_for_level", "min_score": 3, "for_passing": true}',
 'senior_depth_required', 'Senior candidates must show depth',
 'Senior level candidates must score at least 3 on depth_for_level dimension', 'error', 5),

-- Technology sector evaluation
('technology', 'software_eng', NULL, 'technical', 'required_dimension',
 '{"dimension": "technical_accuracy", "weight": 1.5}',
 'tech_accuracy_critical', 'Technical accuracy is critical for engineers',
 'Software engineering technical questions must heavily weight correctness', 'error', 5),

('technology', 'software_eng', NULL, 'technical', 'required_signal',
 '{"signals": ["tradeoff_analysis", "complexity_consideration", "scalability_mention"], "min_count": 1}',
 'tech_tradeoffs', 'Engineers must discuss tradeoffs',
 'Technical responses should include tradeoff analysis or complexity considerations', 'warning', 20),

('technology', 'software_eng', 'senior', 'technical', 'required_signal',
 '{"signals": ["system_thinking", "cross_team_impact", "long_term_maintenance"], "min_count": 2}',
 'senior_eng_breadth', 'Senior engineers need system-level thinking',
 'Senior engineer technical responses must demonstrate system-level and cross-team thinking', 'error', 10),

-- Finance sector evaluation
('finance', NULL, NULL, NULL, 'required_signal',
 '{"signals": ["numerical_precision", "risk_awareness", "regulatory_consideration"], "min_count": 1}',
 'finance_rigor', 'Finance responses need precision',
 'Finance responses should demonstrate numerical precision and risk awareness', 'warning', 15),

('finance', NULL, NULL, 'behavioral', 'red_flag_mandatory',
 '{"flags": ["blame_shifting", "lack_of_accountability", "ethical_shortcuts"]}',
 'finance_ethics_redflags', 'Finance must flag ethical issues',
 'Finance evaluations must check for ethical red flags given regulatory environment', 'error', 5),

-- Consulting sector evaluation
('consulting', NULL, NULL, NULL, 'required_signal',
 '{"signals": ["structured_framework", "hypothesis_driven", "so_what_insight"], "min_count": 2}',
 'consulting_structure', 'Consulting needs frameworks',
 'Consulting responses must demonstrate structured, hypothesis-driven thinking', 'error', 10),

('consulting', NULL, NULL, 'situational', 'required_dimension',
 '{"dimension": "communication", "weight": 1.3}',
 'consulting_communication_weight', 'Communication critical for consulting',
 'Consulting situational questions must heavily weight communication clarity', 'error', 10),

-- Sales sector evaluation
('sales', NULL, NULL, NULL, 'required_signal',
 '{"signals": ["customer_focus", "value_articulation", "objection_handling"], "min_count": 2}',
 'sales_customer_focus', 'Sales must show customer orientation',
 'Sales responses must demonstrate customer focus and value articulation', 'error', 10),

('sales', NULL, NULL, 'situational', 'required_signal',
 '{"signals": ["active_listening_evidence", "qualification_questions", "next_steps_clarity"], "min_count": 1}',
 'sales_process', 'Sales situational needs process awareness',
 'Sales situational responses should show sales process awareness', 'warning', 20)

ON CONFLICT (sector_slug, role_slug, level_slug, question_category, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- SEED DATA: SECTOR SCORING SIGNALS
-- ============================================================================
INSERT INTO sector_scoring_signals (sector_slug, role_slug, signal_type, dimension_slug, signal_text, signal_weight, applies_to_categories, example_good, example_poor) VALUES

-- Technology signals
('technology', 'software_eng', 'positive', 'technical_competency', 'Mentions time/space complexity', 1.2, ARRAY['technical'],
 'The solution runs in O(n log n) time and O(n) space', 'Just said it works without analyzing performance'),
('technology', 'software_eng', 'positive', 'technical_competency', 'Discusses edge cases proactively', 1.1, ARRAY['technical'],
 'We need to handle empty input, null values, and integer overflow', 'Only considered happy path'),
('technology', 'software_eng', 'positive', 'problem_solving', 'Considers scalability', 1.2, ARRAY['technical', 'situational'],
 'At 10M users, we would need to shard the database and add caching', 'Solution only works for small scale'),
('technology', 'software_eng', 'negative', 'communication', 'Uses jargon without explanation', 0.8, ARRAY['behavioral'],
 NULL, 'Threw around acronyms without checking understanding'),
('technology', 'software_eng', 'required', 'depth_for_level', 'Shows system-level thinking', 1.5, ARRAY['technical', 'situational'],
 'This change would affect the payment service, notification system, and analytics pipeline', 'Only focused on immediate code change'),

-- Finance signals
('finance', NULL, 'positive', 'analytical_thinking', 'Uses quantitative reasoning', 1.3, ARRAY['technical', 'situational'],
 'Based on DCF analysis, the fair value is approximately $45 per share', 'Just gave a gut feeling without numbers'),
('finance', NULL, 'positive', 'attention_to_detail', 'Identifies risks and edge cases', 1.2, ARRAY['situational'],
 'We need to consider currency risk, counterparty risk, and regulatory changes', 'Overlooked obvious risks'),
('finance', NULL, 'negative', 'integrity', 'Suggests cutting ethical corners', 2.0, ARRAY['behavioral', 'situational'],
 NULL, 'Suggested ways to technically comply while violating spirit of rules'),
('finance', NULL, 'required', 'depth_for_level', 'Demonstrates regulatory awareness', 1.3, ARRAY['situational'],
 'This approach would need SEC approval under Regulation D', 'Showed no awareness of regulatory requirements'),

-- Consulting signals
('consulting', NULL, 'positive', 'communication', 'Uses clear structure (e.g., MECE)', 1.4, ARRAY['situational'],
 'I would break this into three mutually exclusive areas: market, operations, and talent', 'Rambling, unstructured response'),
('consulting', NULL, 'positive', 'problem_solving', 'Starts with hypothesis', 1.2, ARRAY['situational'],
 'My initial hypothesis is that declining margins are due to input cost increases', 'Jumped to solution without framing problem'),
('consulting', NULL, 'positive', 'communication', 'Ends with so-what/recommendation', 1.1, ARRAY['situational', 'behavioral'],
 'The key implication is that we should prioritize market A over B', 'Ended without clear takeaway'),
('consulting', NULL, 'negative', 'communication', 'Answers without clarifying questions', 0.9, ARRAY['situational'],
 NULL, 'Dove into answer without understanding the full context'),

-- Sales signals
('sales', NULL, 'positive', 'persuasion', 'Articulates value proposition clearly', 1.3, ARRAY['situational'],
 'Our solution would save you 20 hours per week and reduce errors by 50%', 'Focused on features not benefits'),
('sales', NULL, 'positive', 'resilience', 'Shows learning from rejection', 1.2, ARRAY['behavioral'],
 'After losing that deal, I analyzed what went wrong and adjusted my approach', 'Blamed external factors for losses'),
('sales', NULL, 'positive', 'communication', 'Asks discovery questions', 1.3, ARRAY['situational'],
 'Before I propose a solution, can you tell me about your current process?', 'Jumped to pitching without understanding needs'),
('sales', NULL, 'negative', 'integrity', 'Overpromises or misrepresents', 1.5, ARRAY['situational'],
 NULL, 'Made claims that could not be delivered')

ON CONFLICT DO NOTHING;

-- ============================================================================
-- SEED DATA: ROLE COMPETENCY REQUIREMENTS
-- ============================================================================
INSERT INTO role_competency_requirements (role_slug, level_slug, sector_slug, competency_slug, is_required, minimum_score, weight, expected_depth, must_have_elements) VALUES

-- Software Engineer requirements
('software_eng', 'junior', 'technology', 'problem_solving', true, 3.0, 1.0, 'Can solve well-defined problems with guidance', ARRAY['breaks down problem', 'considers basic edge cases']),
('software_eng', 'junior', 'technology', 'technical_expertise', true, 2.5, 1.2, 'Solid fundamentals, learning more advanced concepts', ARRAY['knows core data structures', 'can write clean code']),
('software_eng', 'mid', 'technology', 'problem_solving', true, 3.5, 1.0, 'Independently solves moderately complex problems', ARRAY['systematic approach', 'considers tradeoffs']),
('software_eng', 'mid', 'technology', 'technical_expertise', true, 3.5, 1.2, 'Strong in core areas, developing breadth', ARRAY['optimizes solutions', 'understands systems']),
('software_eng', 'senior', 'technology', 'system_design', true, 3.5, 1.3, 'Designs systems considering scale and maintainability', ARRAY['scalability thinking', 'reliability patterns', 'cross-service impact']),
('software_eng', 'senior', 'technology', 'leadership', true, 3.0, 1.0, 'Influences technical decisions, mentors others', ARRAY['mentoring examples', 'technical direction setting']),
('software_eng', 'staff', 'technology', 'system_design', true, 4.0, 1.5, 'Architects company-wide systems', ARRAY['org-wide impact', 'long-term vision', 'technology strategy']),

-- Product Manager requirements
('pm', 'mid', 'technology', 'product_sense', true, 3.5, 1.3, 'Makes sound product decisions with data', ARRAY['user empathy', 'data-driven decisions', 'prioritization framework']),
('pm', 'mid', 'technology', 'communication', true, 3.5, 1.2, 'Clearly articulates product vision to stakeholders', ARRAY['stakeholder alignment', 'clear requirements']),
('pm', 'senior', 'technology', 'product_sense', true, 4.0, 1.3, 'Drives product strategy with market insight', ARRAY['market analysis', 'competitive positioning', 'vision articulation']),
('pm', 'senior', 'technology', 'leadership', true, 3.5, 1.1, 'Influences without authority across teams', ARRAY['cross-functional influence', 'conflict resolution']),

-- SDR requirements
('sdr', 'junior', 'sales', 'resilience', true, 3.0, 1.2, 'Handles rejection and maintains motivation', ARRAY['bounces back from no', 'maintains activity levels']),
('sdr', 'junior', 'sales', 'communication', true, 3.0, 1.1, 'Clear and confident phone/email communication', ARRAY['value articulation', 'professional tone']),
('sdr', 'mid', 'sales', 'persuasion', true, 3.5, 1.3, 'Effectively handles objections and creates interest', ARRAY['objection handling', 'discovery questions', 'next step commitment']),

-- Consultant requirements
('consultant', 'junior', 'consulting', 'problem_solving', true, 3.0, 1.2, 'Applies basic frameworks systematically', ARRAY['structured approach', 'logical flow']),
('consultant', 'junior', 'consulting', 'communication', true, 3.0, 1.1, 'Communicates analysis clearly', ARRAY['clear synthesis', 'professional presence']),
('consultant', 'senior', 'consulting', 'client_management', true, 3.5, 1.3, 'Builds trusted advisor relationships', ARRAY['executive presence', 'difficult conversations', 'trust building']),
('consultant', 'senior', 'consulting', 'leadership', true, 3.5, 1.2, 'Leads teams and develops talent', ARRAY['team leadership', 'feedback delivery', 'mentoring'])

ON CONFLICT (role_slug, level_slug, sector_slug, competency_slug) DO UPDATE SET
    is_required = EXCLUDED.is_required,
    minimum_score = EXCLUDED.minimum_score,
    weight = EXCLUDED.weight,
    expected_depth = EXCLUDED.expected_depth,
    must_have_elements = EXCLUDED.must_have_elements;
