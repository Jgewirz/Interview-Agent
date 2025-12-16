-- Migration 011: Source Provenance Tracking
-- Tracks data provenance and licensing for all ingested questions
-- Foundation for legal compliance and attribution requirements

-- Source registry for tracking data origins
CREATE TABLE IF NOT EXISTS sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Source identification
    source_type TEXT NOT NULL CHECK (source_type IN (
        'kaggle', 'huggingface', 'github', 'onet', 'gov', 'curated', 'youtube', 'internal'
    )),
    source_name TEXT NOT NULL,
    source_url TEXT,

    -- Licensing information
    license_type TEXT CHECK (license_type IN (
        'public_domain', 'cc0', 'cc-by', 'cc-by-sa', 'cc-by-nc',
        'mit', 'apache-2.0', 'fair_use', 'proprietary', 'unknown'
    )),
    license_url TEXT,
    attribution_required BOOLEAN DEFAULT false,
    commercial_use_allowed BOOLEAN DEFAULT true,
    derivative_allowed BOOLEAN DEFAULT true,

    -- Fetch tracking
    last_fetched_at TIMESTAMPTZ,
    fetch_frequency_days INTEGER DEFAULT 30,

    -- Status
    is_active BOOLEAN DEFAULT true,
    is_verified BOOLEAN DEFAULT false,  -- Human-verified license info

    -- Flexible metadata
    metadata JSONB DEFAULT '{}',

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(source_type, source_name)
);

-- Add source tracking columns to questions table
ALTER TABLE questions ADD COLUMN IF NOT EXISTS source_id UUID REFERENCES sources(id) ON DELETE SET NULL;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS original_id TEXT;  -- ID from source system
ALTER TABLE questions ADD COLUMN IF NOT EXISTS is_derived BOOLEAN DEFAULT false;  -- True if we transformed/summarized

-- Fetch log for tracking collection runs
CREATE TABLE IF NOT EXISTS source_fetch_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE CASCADE,

    -- Fetch results
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    items_fetched INTEGER DEFAULT 0,
    items_inserted INTEGER DEFAULT 0,
    items_skipped INTEGER DEFAULT 0,
    items_updated INTEGER DEFAULT 0,

    -- Status
    status TEXT NOT NULL CHECK (status IN ('success', 'partial', 'failed')),
    error_message TEXT,
    duration_seconds INTEGER,

    -- Metadata
    metadata JSONB DEFAULT '{}'  -- Additional fetch-specific info
);

-- Seed approved sources (public domain / open license only)
INSERT INTO sources (source_type, source_name, source_url, license_type, license_url, attribution_required, commercial_use_allowed, derivative_allowed, is_verified, metadata)
VALUES
    -- Government sources (public domain)
    ('onet', 'O*NET OnLine', 'https://www.onetonline.org/', 'public_domain',
     'https://www.onetonline.org/help/disclaimer/', true, true, true, true,
     '{"description": "Occupational Information Network - US Department of Labor", "data_types": ["competencies", "skills", "tasks"]}'::jsonb),

    ('gov', 'OPM Structured Interview Guide', 'https://www.opm.gov/', 'public_domain',
     NULL, true, true, true, true,
     '{"description": "US Office of Personnel Management interview framework"}'::jsonb),

    -- Curated internal content (proprietary license for internal use)
    ('curated', 'Company Questions Bank', NULL, 'proprietary',
     NULL, false, true, true, true,
     '{"description": "Internally curated FAANG-style interview questions"}'::jsonb),

    ('curated', 'Competency Questions Bank', NULL, 'proprietary',
     NULL, false, true, true, true,
     '{"description": "Competency-based behavioral questions"}'::jsonb),

    ('curated', 'Industry Questions Bank', NULL, 'proprietary',
     NULL, false, true, true, true,
     '{"description": "Industry-specific interview questions"}'::jsonb),

    -- Open source GitHub repos (typical MIT/Apache licenses)
    ('github', 'Awesome Interview Questions', 'https://github.com/DopplerHQ/awesome-interview-questions', 'cc0',
     NULL, false, true, true, false,
     '{"description": "Curated list of interview questions from various tech topics"}'::jsonb),

    -- Tech Interview Handbook (MIT license)
    ('github', 'Tech Interview Handbook', 'https://github.com/yangshun/tech-interview-handbook', 'mit',
     'https://github.com/yangshun/tech-interview-handbook/blob/main/LICENSE', true, true, true, true,
     '{"description": "Comprehensive technical interview preparation guide"}'::jsonb)

ON CONFLICT (source_type, source_name) DO UPDATE SET
    source_url = EXCLUDED.source_url,
    license_type = EXCLUDED.license_type,
    license_url = EXCLUDED.license_url,
    attribution_required = EXCLUDED.attribution_required,
    is_verified = EXCLUDED.is_verified,
    metadata = EXCLUDED.metadata,
    updated_at = NOW();

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_questions_source ON questions(source_id) WHERE source_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_questions_original_id ON questions(original_id) WHERE original_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_sources_type ON sources(source_type);
CREATE INDEX IF NOT EXISTS idx_sources_active ON sources(is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_source_fetch_log_source ON source_fetch_log(source_id);
CREATE INDEX IF NOT EXISTS idx_source_fetch_log_status ON source_fetch_log(status, fetched_at DESC);

-- Function to update timestamps
CREATE OR REPLACE FUNCTION update_sources_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for updated_at on sources
DROP TRIGGER IF EXISTS trigger_sources_updated_at ON sources;
CREATE TRIGGER trigger_sources_updated_at
    BEFORE UPDATE ON sources
    FOR EACH ROW
    EXECUTE FUNCTION update_sources_updated_at();
