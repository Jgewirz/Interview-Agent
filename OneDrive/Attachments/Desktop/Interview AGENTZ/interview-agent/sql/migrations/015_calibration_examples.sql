-- Migration 015: Calibration Examples for LLM Training
-- Golden dataset of expert-scored Q&A pairs for LLM calibration

-- ============================================================================
-- CALIBRATION EXAMPLES TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS calibration_examples (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Question context
    question_text TEXT NOT NULL,
    question_category TEXT NOT NULL CHECK (question_category IN ('behavioral', 'technical', 'situational', 'general')),
    question_id UUID,  -- Link to questions table if from DB

    -- Response to evaluate
    response_text TEXT NOT NULL,

    -- Context for evaluation
    sector_slug TEXT NOT NULL,
    role_slug TEXT NOT NULL,
    level_slug TEXT NOT NULL,

    -- Expert Scores (Ground Truth)
    expert_overall_score DECIMAL(2,1) NOT NULL CHECK (expert_overall_score >= 1.0 AND expert_overall_score <= 5.0),
    expert_dimension_scores JSONB NOT NULL,
    -- Structure: {
    --   "dimension_slug": {
    --     "score": 4,
    --     "evidence": "exact quote from response",
    --     "reasoning": "why this score"
    --   }
    -- }

    -- Calibration metadata
    calibration_type TEXT NOT NULL CHECK (calibration_type IN (
        'anchor_1',      -- Clear failure example (score ~1)
        'anchor_2',      -- Below expectations (score ~2)
        'anchor_3',      -- Meets bar (score ~3)
        'anchor_4',      -- Strong (score ~4)
        'anchor_5',      -- Exceptional (score ~5)
        'edge_case',     -- Borderline/tricky case
        'red_flag',      -- Contains specific red flags to detect
        'sector_specific' -- Tests sector-specific signals
    )),

    -- Expert notes
    expert_notes TEXT,
    why_this_score TEXT,  -- Explanation for training

    -- Generation/Review tracking
    generated_by TEXT,  -- 'llm' or 'human'
    generation_prompt TEXT,  -- Prompt used if LLM-generated
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    is_verified BOOLEAN DEFAULT false,
    review_notes TEXT,

    -- Quality flags
    is_active BOOLEAN DEFAULT true,
    quality_score DECIMAL(2,1),  -- 1-5 quality rating of the example itself

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    -- Foreign keys
    FOREIGN KEY (sector_slug) REFERENCES sectors(slug),
    FOREIGN KEY (question_id) REFERENCES questions(id)
);

-- ============================================================================
-- CALIBRATION SETS TABLE
-- Group calibration examples into training sets
-- ============================================================================
CREATE TABLE IF NOT EXISTS calibration_sets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    name TEXT NOT NULL UNIQUE,
    description TEXT,

    -- Scope
    sector_slug TEXT,  -- NULL = all sectors
    role_slug TEXT,    -- NULL = all roles
    level_slug TEXT,   -- NULL = all levels

    -- Metadata
    example_count INT DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    version INT DEFAULT 1,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Link examples to sets
CREATE TABLE IF NOT EXISTS calibration_set_examples (
    set_id UUID NOT NULL REFERENCES calibration_sets(id),
    example_id UUID NOT NULL REFERENCES calibration_examples(id),
    display_order INT DEFAULT 0,
    PRIMARY KEY (set_id, example_id)
);

-- ============================================================================
-- CALIBRATION REVIEW QUEUE
-- Track human review of LLM-generated examples
-- ============================================================================
CREATE TABLE IF NOT EXISTS calibration_review_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    example_id UUID NOT NULL REFERENCES calibration_examples(id),

    -- Review status
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_review', 'approved', 'rejected', 'needs_revision')),
    priority INT DEFAULT 5,  -- 1=highest, 10=lowest

    -- Assignment
    assigned_to TEXT,
    assigned_at TIMESTAMPTZ,

    -- Review outcome
    original_scores JSONB,  -- Scores before review
    adjusted_scores JSONB,  -- Scores after review (if changed)
    score_adjustments JSONB,  -- Delta between original and adjusted

    -- Review notes
    reviewer_notes TEXT,
    rejection_reason TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

-- ============================================================================
-- CALIBRATION ACCURACY TRACKING
-- Track how well LLM matches expert scores
-- ============================================================================
CREATE TABLE IF NOT EXISTS calibration_accuracy_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    example_id UUID NOT NULL REFERENCES calibration_examples(id),

    -- Evaluation context
    evaluation_timestamp TIMESTAMPTZ DEFAULT NOW(),
    model_name TEXT,  -- e.g., 'gpt-4o-mini', 'gpt-4-turbo'

    -- Scores
    expert_score DECIMAL(2,1) NOT NULL,
    llm_score DECIMAL(2,1) NOT NULL,
    score_error DECIMAL(2,1) NOT NULL,  -- abs(expert - llm)

    -- Dimension-level accuracy
    dimension_errors JSONB,  -- {dimension: error}

    -- Result
    within_tolerance BOOLEAN NOT NULL,  -- error <= 0.5

    -- Raw LLM output for debugging
    llm_raw_output JSONB
);

-- ============================================================================
-- INDEXES
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_calibration_examples_context
    ON calibration_examples(sector_slug, role_slug, level_slug, question_category);

CREATE INDEX IF NOT EXISTS idx_calibration_examples_verified
    ON calibration_examples(is_verified) WHERE is_verified = true;

CREATE INDEX IF NOT EXISTS idx_calibration_examples_type
    ON calibration_examples(calibration_type);

CREATE INDEX IF NOT EXISTS idx_calibration_examples_score
    ON calibration_examples(expert_overall_score);

CREATE INDEX IF NOT EXISTS idx_calibration_review_queue_status
    ON calibration_review_queue(status) WHERE status = 'pending';

CREATE INDEX IF NOT EXISTS idx_calibration_accuracy_example
    ON calibration_accuracy_log(example_id);

-- ============================================================================
-- TRIGGERS
-- ============================================================================

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_calibration_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER calibration_examples_updated
    BEFORE UPDATE ON calibration_examples
    FOR EACH ROW
    EXECUTE FUNCTION update_calibration_timestamp();

-- Update set example count
CREATE OR REPLACE FUNCTION update_set_example_count()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE calibration_sets SET example_count = example_count + 1 WHERE id = NEW.set_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE calibration_sets SET example_count = example_count - 1 WHERE id = OLD.set_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER calibration_set_examples_count
    AFTER INSERT OR DELETE ON calibration_set_examples
    FOR EACH ROW
    EXECUTE FUNCTION update_set_example_count();

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Get calibration examples for a context (with score diversity)
CREATE OR REPLACE FUNCTION get_calibration_examples(
    p_sector_slug TEXT,
    p_role_slug TEXT,
    p_level_slug TEXT,
    p_question_category TEXT,
    p_num_examples INT DEFAULT 3
)
RETURNS TABLE (
    id UUID,
    question_text TEXT,
    response_text TEXT,
    expert_overall_score DECIMAL,
    expert_dimension_scores JSONB,
    calibration_type TEXT,
    why_this_score TEXT
) AS $$
DECLARE
    low_example RECORD;
    mid_example RECORD;
    high_example RECORD;
BEGIN
    -- Get one low score example (1-2)
    SELECT ce.id, ce.question_text, ce.response_text, ce.expert_overall_score,
           ce.expert_dimension_scores, ce.calibration_type, ce.why_this_score
    INTO low_example
    FROM calibration_examples ce
    WHERE ce.sector_slug = p_sector_slug
      AND ce.role_slug = p_role_slug
      AND ce.level_slug = p_level_slug
      AND ce.question_category = p_question_category
      AND ce.is_verified = true
      AND ce.is_active = true
      AND ce.expert_overall_score <= 2.5
    ORDER BY RANDOM()
    LIMIT 1;

    -- Get one mid score example (2.5-3.5)
    SELECT ce.id, ce.question_text, ce.response_text, ce.expert_overall_score,
           ce.expert_dimension_scores, ce.calibration_type, ce.why_this_score
    INTO mid_example
    FROM calibration_examples ce
    WHERE ce.sector_slug = p_sector_slug
      AND ce.role_slug = p_role_slug
      AND ce.level_slug = p_level_slug
      AND ce.question_category = p_question_category
      AND ce.is_verified = true
      AND ce.is_active = true
      AND ce.expert_overall_score > 2.5 AND ce.expert_overall_score <= 3.5
    ORDER BY RANDOM()
    LIMIT 1;

    -- Get one high score example (3.5-5)
    SELECT ce.id, ce.question_text, ce.response_text, ce.expert_overall_score,
           ce.expert_dimension_scores, ce.calibration_type, ce.why_this_score
    INTO high_example
    FROM calibration_examples ce
    WHERE ce.sector_slug = p_sector_slug
      AND ce.role_slug = p_role_slug
      AND ce.level_slug = p_level_slug
      AND ce.question_category = p_question_category
      AND ce.is_verified = true
      AND ce.is_active = true
      AND ce.expert_overall_score > 3.5
    ORDER BY RANDOM()
    LIMIT 1;

    -- Return the diverse set
    IF low_example IS NOT NULL THEN
        RETURN QUERY SELECT low_example.id, low_example.question_text, low_example.response_text,
                            low_example.expert_overall_score, low_example.expert_dimension_scores,
                            low_example.calibration_type, low_example.why_this_score;
    END IF;

    IF mid_example IS NOT NULL THEN
        RETURN QUERY SELECT mid_example.id, mid_example.question_text, mid_example.response_text,
                            mid_example.expert_overall_score, mid_example.expert_dimension_scores,
                            mid_example.calibration_type, mid_example.why_this_score;
    END IF;

    IF high_example IS NOT NULL THEN
        RETURN QUERY SELECT high_example.id, high_example.question_text, high_example.response_text,
                            high_example.expert_overall_score, high_example.expert_dimension_scores,
                            high_example.calibration_type, high_example.why_this_score;
    END IF;

    RETURN;
END;
$$ LANGUAGE plpgsql;

-- Calculate calibration accuracy for a context
CREATE OR REPLACE FUNCTION get_calibration_accuracy(
    p_sector_slug TEXT DEFAULT NULL,
    p_role_slug TEXT DEFAULT NULL,
    p_model_name TEXT DEFAULT NULL
)
RETURNS TABLE (
    total_evaluations BIGINT,
    within_tolerance_count BIGINT,
    accuracy_percentage DECIMAL,
    mean_error DECIMAL,
    max_error DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COUNT(*)::BIGINT as total_evaluations,
        SUM(CASE WHEN cal.within_tolerance THEN 1 ELSE 0 END)::BIGINT as within_tolerance_count,
        ROUND(100.0 * SUM(CASE WHEN cal.within_tolerance THEN 1 ELSE 0 END) / COUNT(*), 2) as accuracy_percentage,
        ROUND(AVG(cal.score_error), 2) as mean_error,
        MAX(cal.score_error) as max_error
    FROM calibration_accuracy_log cal
    JOIN calibration_examples ce ON cal.example_id = ce.id
    WHERE (p_sector_slug IS NULL OR ce.sector_slug = p_sector_slug)
      AND (p_role_slug IS NULL OR ce.role_slug = p_role_slug)
      AND (p_model_name IS NULL OR cal.model_name = p_model_name);
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- SEED DATA: Initial Calibration Sets
-- ============================================================================
INSERT INTO calibration_sets (name, description, sector_slug, role_slug, level_slug) VALUES
('healthcare_ma_all', 'Healthcare Medical Assistant calibration examples', 'healthcare', 'medical_assistant', NULL),
('healthcare_rn_all', 'Healthcare Registered Nurse calibration examples', 'healthcare', 'registered_nurse', NULL),
('technology_swe_junior', 'Technology Software Engineer Junior calibration', 'technology', 'software_eng', 'junior'),
('technology_swe_senior', 'Technology Software Engineer Senior calibration', 'technology', 'software_eng', 'senior'),
('technology_pm_mid', 'Technology Product Manager Mid calibration', 'technology', 'pm', 'mid'),
('sales_sdr_junior', 'Sales SDR Junior calibration examples', 'sales', 'sdr', 'junior'),
('finance_analyst_mid', 'Finance Analyst Mid calibration examples', 'finance', 'financial_analyst', 'mid'),
('consulting_all', 'Consulting calibration examples (all roles)', 'consulting', NULL, NULL),
('universal_behavioral', 'Universal behavioral question calibration', NULL, NULL, NULL),
('universal_situational', 'Universal situational question calibration', NULL, NULL, NULL)
ON CONFLICT (name) DO NOTHING;
