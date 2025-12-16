-- Migration 010: Enhanced Rubric-Driven Scoring System
-- Implements evidence-based scoring with BARS anchors, level customization, and practice recommendations

-- ============================================================================
-- SCORING DIMENSIONS (Enum-like table with metadata)
-- ============================================================================
CREATE TABLE IF NOT EXISTS scoring_dimensions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,
    applicable_to TEXT[] DEFAULT ARRAY['all'],  -- question types: behavioral, technical, situational, general
    weight_default DECIMAL(3,2) DEFAULT 1.0,
    display_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert standard scoring dimensions
INSERT INTO scoring_dimensions (slug, name, description, applicable_to, weight_default, display_order) VALUES
('relevance', 'Relevance', 'How directly the answer addresses the question asked', ARRAY['all'], 1.0, 1),
('structure', 'Structure/Clarity', 'Organization, STAR framework usage, logical flow', ARRAY['behavioral', 'situational'], 1.0, 2),
('depth_for_level', 'Depth for Level', 'Appropriate detail and complexity for experience level', ARRAY['all'], 1.2, 3),
('correctness', 'Correctness/Accuracy', 'Technical accuracy and factual correctness', ARRAY['technical'], 1.5, 4),
('reasoning_tradeoffs', 'Reasoning & Tradeoffs', 'Quality of analysis, consideration of alternatives', ARRAY['technical', 'situational'], 1.3, 5),
('communication', 'Communication', 'Clarity, articulation, professional language', ARRAY['all'], 0.8, 6),
('ownership', 'Ownership/Leadership', 'Taking responsibility, driving outcomes', ARRAY['behavioral', 'situational'], 1.0, 7),
('impact', 'Outcome/Impact', 'Measurable results, quantified achievements', ARRAY['behavioral', 'situational'], 1.2, 8),
('professionalism', 'Professionalism', 'Tone, composure, appropriate demeanor', ARRAY['all'], 0.5, 9)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    description = EXCLUDED.description,
    applicable_to = EXCLUDED.applicable_to,
    weight_default = EXCLUDED.weight_default,
    display_order = EXCLUDED.display_order;

-- ============================================================================
-- BARS ANCHORS (Behaviorally Anchored Rating Scale by Level)
-- ============================================================================
CREATE TABLE IF NOT EXISTS bars_anchors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dimension_slug TEXT NOT NULL REFERENCES scoring_dimensions(slug),
    level_slug TEXT,  -- NULL = all levels, or specific: junior, mid, senior, staff, etc.
    role_slug TEXT,   -- NULL = all roles, or specific: software_eng, pm, etc.

    -- Anchor descriptions for each score (1-5 scale)
    score_1_anchor TEXT NOT NULL,  -- Missing fundamentals
    score_2_anchor TEXT NOT NULL,  -- Below expectations
    score_3_anchor TEXT NOT NULL,  -- Meets level expectations
    score_4_anchor TEXT NOT NULL,  -- Above expectations
    score_5_anchor TEXT NOT NULL,  -- Exceptional

    -- Signal phrases to look for at each level
    score_1_signals JSONB DEFAULT '[]',
    score_3_signals JSONB DEFAULT '[]',
    score_5_signals JSONB DEFAULT '[]',

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(dimension_slug, level_slug, role_slug)
);

-- Insert default BARS anchors (generic, applicable to all levels/roles)
INSERT INTO bars_anchors (dimension_slug, level_slug, role_slug, score_1_anchor, score_2_anchor, score_3_anchor, score_4_anchor, score_5_anchor, score_1_signals, score_3_signals, score_5_signals) VALUES
-- Relevance
('relevance', NULL, NULL,
 'Does not address the question; completely off-topic',
 'Partially addresses question but misses key aspects',
 'Directly answers the question with appropriate focus',
 'Comprehensive answer that anticipates follow-ups',
 'Exceptionally targeted response that reframes question insight',
 '["tangent", "unrelated", "different topic", "misunderstood"]',
 '["answered", "addressed", "responded to", "covered"]',
 '["anticipated", "proactively", "additionally", "beyond the question"]'),

-- Structure
('structure', NULL, NULL,
 'No discernible structure; rambling or incoherent',
 'Some structure but disorganized or hard to follow',
 'Clear structure with logical flow (STAR for behavioral)',
 'Well-organized with smooth transitions and clear sections',
 'Masterful structure that enhances understanding and engagement',
 '["rambling", "jumped around", "unclear", "disorganized"]',
 '["first", "then", "as a result", "situation", "task", "action", "result"]',
 '["let me structure", "three main points", "to summarize", "the key takeaway"]'),

-- Depth for Level
('depth_for_level', NULL, NULL,
 'Surface-level only; lacks any meaningful detail',
 'Some detail but insufficient for the experience level',
 'Appropriate depth matching the expected experience level',
 'Rich detail that demonstrates strong expertise',
 'Exceptional depth showing mastery beyond expectations',
 '["vague", "generic", "no details", "superficial"]',
 '["specifically", "for example", "in particular", "the reason"]',
 '["diving deeper", "nuance", "edge case", "consideration", "tradeoff"]'),

-- Correctness (Technical)
('correctness', NULL, NULL,
 'Fundamentally incorrect or contains major errors',
 'Contains some errors or misconceptions',
 'Technically accurate with minor gaps acceptable',
 'Highly accurate with comprehensive coverage',
 'Perfectly accurate with expert-level precision',
 '["wrong", "incorrect", "error", "mistake", "misconception"]',
 '["correct", "accurate", "proper", "standard"]',
 '["precisely", "technically", "the specification", "according to"]'),

-- Reasoning & Tradeoffs
('reasoning_tradeoffs', NULL, NULL,
 'No reasoning provided; assertions without justification',
 'Limited reasoning; fails to consider alternatives',
 'Sound reasoning with acknowledgment of tradeoffs',
 'Strong analysis comparing multiple approaches',
 'Exceptional reasoning with nuanced tradeoff analysis',
 '["just because", "no reason", "didn''t consider", "ignored"]',
 '["because", "the tradeoff", "alternatively", "pros and cons"]',
 '["weighing", "considering", "optimizing for", "depending on context"]'),

-- Communication
('communication', NULL, NULL,
 'Very poor communication; difficult to understand',
 'Below average clarity; excessive filler or jargon',
 'Clear and professional communication',
 'Excellent articulation with engaging delivery',
 'Exceptional communication that inspires confidence',
 '["um", "like", "you know", "unclear", "confusing"]',
 '["clear", "articulate", "professional"]',
 '["compelling", "engaging", "confident", "persuasive"]'),

-- Ownership
('ownership', NULL, NULL,
 'Blames others; no ownership of outcomes',
 'Minimal ownership; primarily describes team work',
 'Takes appropriate ownership of their contributions',
 'Strong ownership with initiative and accountability',
 'Exceptional ownership driving outcomes beyond expectations',
 '["they did", "wasn''t my fault", "someone else", "team decided"]',
 '["I did", "I decided", "my responsibility", "I owned"]',
 '["I drove", "I led", "I initiated", "I took charge"]'),

-- Impact
('impact', NULL, NULL,
 'No measurable impact or outcomes mentioned',
 'Vague impact without quantification',
 'Clear outcomes with some quantification',
 'Strong impact with meaningful metrics',
 'Exceptional impact with compelling business results',
 '["no results", "unclear outcome", "didn''t measure"]',
 '["resulted in", "led to", "achieved", "delivered"]',
 '["increased by X%", "reduced by", "saved $", "grew from X to Y"]'),

-- Professionalism
('professionalism', NULL, NULL,
 'Unprofessional tone or inappropriate content',
 'Somewhat unprofessional; questionable judgment',
 'Professional and appropriate throughout',
 'Highly professional with excellent composure',
 'Exemplary professionalism under any circumstance',
 '["inappropriate", "unprofessional", "rude", "dismissive"]',
 '["professional", "appropriate", "respectful"]',
 '["poised", "composed", "diplomatic", "graceful"]')
ON CONFLICT (dimension_slug, level_slug, role_slug) DO UPDATE SET
    score_1_anchor = EXCLUDED.score_1_anchor,
    score_2_anchor = EXCLUDED.score_2_anchor,
    score_3_anchor = EXCLUDED.score_3_anchor,
    score_4_anchor = EXCLUDED.score_4_anchor,
    score_5_anchor = EXCLUDED.score_5_anchor,
    score_1_signals = EXCLUDED.score_1_signals,
    score_3_signals = EXCLUDED.score_3_signals,
    score_5_signals = EXCLUDED.score_5_signals,
    updated_at = NOW();

-- ============================================================================
-- COMPETENCY RUBRICS (Fallback rubrics by competency)
-- ============================================================================
CREATE TABLE IF NOT EXISTS competency_rubrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    competency_slug TEXT NOT NULL,
    dimension_slug TEXT NOT NULL REFERENCES scoring_dimensions(slug),
    level_slug TEXT,  -- NULL = all levels

    -- What to look for
    must_have_signals JSONB NOT NULL DEFAULT '[]',
    nice_to_have_signals JSONB DEFAULT '[]',
    red_flag_signals JSONB DEFAULT '[]',

    -- Scoring guidance
    min_signals_for_3 INTEGER DEFAULT 2,
    min_signals_for_5 INTEGER DEFAULT 4,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(competency_slug, dimension_slug, level_slug)
);

-- ============================================================================
-- ENHANCED RESPONSE SCORES (with evidence tracking)
-- ============================================================================
-- Add columns to existing response_scores table
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS dimension_slug TEXT;
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS confidence DECIMAL(3,2);
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS evidence_quotes JSONB DEFAULT '[]';
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS evidence_offsets JSONB DEFAULT '[]';
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS missed_signals JSONB DEFAULT '[]';
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS red_flags_triggered JSONB DEFAULT '[]';
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS rubric_version_id UUID;
ALTER TABLE response_scores ADD COLUMN IF NOT EXISTS scorer_type TEXT DEFAULT 'llm';

-- ============================================================================
-- SESSION AGGREGATIONS (Summary scoring at session level)
-- ============================================================================
CREATE TABLE IF NOT EXISTS session_aggregations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,

    -- Competency-level scores
    competency_scores JSONB NOT NULL DEFAULT '[]',
    -- Format: [{"slug": "leadership", "avg_score": 3.5, "evidence_count": 4, "questions": [1,3,5]}]

    -- Dimension-level aggregates
    dimension_averages JSONB NOT NULL DEFAULT '{}',
    -- Format: {"relevance": 4.2, "structure": 3.8, ...}

    -- Strengths and gaps
    top_strengths JSONB DEFAULT '[]',
    -- Format: [{"dimension": "communication", "evidence": ["Clear explanation", "Good structure"]}]

    top_gaps JSONB DEFAULT '[]',
    -- Format: [{"dimension": "depth_for_level", "missed": ["No tradeoffs", "Vague metrics"]}]

    -- Overall assessment
    overall_score DECIMAL(3,2),
    overall_band TEXT,  -- 'needs_work', 'developing', 'meets_bar', 'strong', 'exceptional'
    summary_text TEXT,

    -- Metadata
    scored_at TIMESTAMPTZ DEFAULT NOW(),
    scorer_version TEXT,

    UNIQUE(session_id)
);

-- ============================================================================
-- PRACTICE RECOMMENDATIONS
-- ============================================================================
CREATE TABLE IF NOT EXISTS practice_recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES interview_sessions(id) ON DELETE CASCADE,

    -- Recommendation type
    recommendation_type TEXT NOT NULL,  -- 'ask_followup', 'drill_competency', 'practice_dimension', 'try_harder_questions'

    -- What to work on
    target_slug TEXT,  -- competency_slug, dimension_slug, or question category
    target_type TEXT,  -- 'competency', 'dimension', 'category'

    -- Why
    reason TEXT NOT NULL,
    evidence JSONB DEFAULT '[]',

    -- Suggested content
    recommended_question_ids UUID[] DEFAULT '{}',
    difficulty_band_min INTEGER DEFAULT 1,
    difficulty_band_max INTEGER DEFAULT 5,

    -- Priority
    priority INTEGER DEFAULT 3,  -- 1=highest, 5=lowest

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================================
-- RUBRIC VERSIONS (for auditability)
-- ============================================================================
CREATE TABLE IF NOT EXISTS rubric_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version_name TEXT NOT NULL,
    version_number INTEGER NOT NULL,
    bars_snapshot JSONB NOT NULL,  -- Full snapshot of BARS anchors
    competency_rubrics_snapshot JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    is_active BOOLEAN DEFAULT TRUE,

    UNIQUE(version_number)
);

-- Insert initial version
INSERT INTO rubric_versions (version_name, version_number, bars_snapshot, is_active)
SELECT
    'Initial BARS v1.0',
    1,
    jsonb_agg(to_jsonb(ba)),
    TRUE
FROM bars_anchors ba
ON CONFLICT (version_number) DO NOTHING;

-- ============================================================================
-- INDEXES
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_bars_anchors_lookup ON bars_anchors(dimension_slug, level_slug, role_slug);
CREATE INDEX IF NOT EXISTS idx_competency_rubrics_lookup ON competency_rubrics(competency_slug, dimension_slug);
CREATE INDEX IF NOT EXISTS idx_session_aggregations_session ON session_aggregations(session_id);
CREATE INDEX IF NOT EXISTS idx_practice_recommendations_session ON practice_recommendations(session_id);
CREATE INDEX IF NOT EXISTS idx_response_scores_dimension_slug ON response_scores(dimension_slug);

-- ============================================================================
-- HELPER FUNCTIONS
-- ============================================================================

-- Function to get applicable BARS anchors for a dimension/level/role combo
CREATE OR REPLACE FUNCTION get_bars_anchors(
    p_dimension_slug TEXT,
    p_level_slug TEXT DEFAULT NULL,
    p_role_slug TEXT DEFAULT NULL
)
RETURNS TABLE (
    dimension_slug TEXT,
    score_1_anchor TEXT,
    score_2_anchor TEXT,
    score_3_anchor TEXT,
    score_4_anchor TEXT,
    score_5_anchor TEXT,
    score_1_signals JSONB,
    score_3_signals JSONB,
    score_5_signals JSONB
) AS $$
BEGIN
    -- Try exact match first, then fall back to more generic
    RETURN QUERY
    SELECT
        ba.dimension_slug,
        ba.score_1_anchor,
        ba.score_2_anchor,
        ba.score_3_anchor,
        ba.score_4_anchor,
        ba.score_5_anchor,
        ba.score_1_signals,
        ba.score_3_signals,
        ba.score_5_signals
    FROM bars_anchors ba
    WHERE ba.dimension_slug = p_dimension_slug
    ORDER BY
        -- Prefer more specific matches
        (CASE WHEN ba.level_slug = p_level_slug AND ba.role_slug = p_role_slug THEN 0
              WHEN ba.level_slug = p_level_slug AND ba.role_slug IS NULL THEN 1
              WHEN ba.level_slug IS NULL AND ba.role_slug = p_role_slug THEN 2
              WHEN ba.level_slug IS NULL AND ba.role_slug IS NULL THEN 3
              ELSE 4 END)
    LIMIT 1;
END;
$$ LANGUAGE plpgsql;

-- Function to calculate dimension weights for a question type
CREATE OR REPLACE FUNCTION get_dimension_weights(p_question_type TEXT)
RETURNS TABLE (
    dimension_slug TEXT,
    weight DECIMAL(3,2)
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        sd.slug,
        sd.weight_default
    FROM scoring_dimensions sd
    WHERE sd.is_active = TRUE
      AND (
        'all' = ANY(sd.applicable_to)
        OR p_question_type = ANY(sd.applicable_to)
      )
    ORDER BY sd.display_order;
END;
$$ LANGUAGE plpgsql;
