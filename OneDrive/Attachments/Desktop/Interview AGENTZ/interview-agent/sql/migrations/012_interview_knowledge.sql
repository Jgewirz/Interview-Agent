-- Migration 012: Interview Knowledge Base
-- Stores interview tips, techniques, frameworks, and scoring criteria
-- Used by the agent to understand interview structure and provide expert guidance

-- Interview knowledge articles (tips, techniques, frameworks)
CREATE TABLE IF NOT EXISTS interview_knowledge (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Content identification
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,

    -- Categorization
    knowledge_type TEXT NOT NULL CHECK (knowledge_type IN (
        'framework',      -- e.g., STAR format
        'technique',      -- e.g., psychological tricks, self-introduction
        'evaluation',     -- e.g., coding signals, what interviewers look for
        'preparation',    -- e.g., study tips, practice strategies
        'structure',      -- e.g., interview phases, timing
        'best_practice',  -- e.g., interviewer do's and don'ts
        'company_specific' -- e.g., company-specific tips
    )),

    -- Applicability
    applies_to TEXT[] DEFAULT '{}',  -- e.g., ['behavioral', 'technical'] or ['interviewer', 'candidate']
    job_roles TEXT[] DEFAULT '{}',   -- e.g., ['software_eng', 'pm'] or empty for all

    -- Content
    summary TEXT NOT NULL,           -- Brief 1-2 sentence summary
    content TEXT NOT NULL,           -- Full markdown content
    key_points JSONB DEFAULT '[]',   -- Array of bullet points
    examples JSONB DEFAULT '[]',     -- Array of examples

    -- Source tracking
    source TEXT,                     -- e.g., 'tech-interview-handbook'
    source_url TEXT,

    -- Metadata
    display_order INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Scoring criteria / evaluation signals
CREATE TABLE IF NOT EXISTS scoring_criteria (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Identification
    slug TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL CHECK (category IN (
        'communication', 'problem_solving', 'technical_competency',
        'testing', 'behavioral', 'cultural_fit'
    )),

    -- Content
    criterion_name TEXT NOT NULL,
    description TEXT NOT NULL,

    -- Signals
    positive_signals JSONB DEFAULT '[]',   -- What good looks like
    negative_signals JSONB DEFAULT '[]',   -- What bad looks like

    -- Scoring guide
    score_1_description TEXT,  -- What warrants a 1
    score_2_description TEXT,
    score_3_description TEXT,
    score_4_description TEXT,
    score_5_description TEXT,

    -- Applicability
    question_types TEXT[] DEFAULT '{}',  -- Which question types this applies to

    -- Metadata
    weight DECIMAL(3,2) DEFAULT 1.0,  -- Relative importance
    display_order INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Behavioral question examples with STAR breakdown
CREATE TABLE IF NOT EXISTS star_examples (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Link to question (optional)
    question_id UUID REFERENCES questions(id) ON DELETE SET NULL,
    question_text TEXT NOT NULL,  -- The behavioral question

    -- STAR components
    situation TEXT NOT NULL,
    task TEXT NOT NULL,
    action TEXT NOT NULL,
    result TEXT NOT NULL,

    -- Quality indicators demonstrated
    qualities_demonstrated TEXT[] DEFAULT '{}',  -- e.g., ['empathy', 'leadership', 'conflict_management']

    -- Metadata
    job_role TEXT,  -- Which role this example is good for
    difficulty INTEGER DEFAULT 3 CHECK (difficulty BETWEEN 1 AND 5),
    source TEXT,
    is_active BOOLEAN DEFAULT true,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Company-specific behavioral questions and tips
CREATE TABLE IF NOT EXISTS company_interview_tips (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Company identification
    company_name TEXT NOT NULL,
    company_slug TEXT NOT NULL,

    -- Content
    culture_tips TEXT[],            -- Cultural fit tips
    common_questions JSONB DEFAULT '[]',  -- Questions specific to this company
    preparation_tips TEXT[],        -- How to prepare
    interview_format TEXT,          -- Description of their interview process

    -- Metadata
    source TEXT,
    source_url TEXT,
    is_active BOOLEAN DEFAULT true,
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(company_slug)
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_interview_knowledge_type ON interview_knowledge(knowledge_type);
CREATE INDEX IF NOT EXISTS idx_interview_knowledge_active ON interview_knowledge(is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_interview_knowledge_applies ON interview_knowledge USING GIN(applies_to);
CREATE INDEX IF NOT EXISTS idx_scoring_criteria_category ON scoring_criteria(category);
CREATE INDEX IF NOT EXISTS idx_star_examples_qualities ON star_examples USING GIN(qualities_demonstrated);
CREATE INDEX IF NOT EXISTS idx_company_tips_slug ON company_interview_tips(company_slug);

-- Full-text search on knowledge content
CREATE INDEX IF NOT EXISTS idx_interview_knowledge_fts ON interview_knowledge
    USING GIN(to_tsvector('english', title || ' ' || summary || ' ' || content));

-- Trigger for updated_at
CREATE OR REPLACE FUNCTION update_interview_knowledge_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trigger_interview_knowledge_updated_at ON interview_knowledge;
CREATE TRIGGER trigger_interview_knowledge_updated_at
    BEFORE UPDATE ON interview_knowledge
    FOR EACH ROW
    EXECUTE FUNCTION update_interview_knowledge_updated_at();

DROP TRIGGER IF EXISTS trigger_scoring_criteria_updated_at ON scoring_criteria;
CREATE TRIGGER trigger_scoring_criteria_updated_at
    BEFORE UPDATE ON scoring_criteria
    FOR EACH ROW
    EXECUTE FUNCTION update_interview_knowledge_updated_at();
