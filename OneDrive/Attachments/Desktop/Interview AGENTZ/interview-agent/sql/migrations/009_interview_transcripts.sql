-- Migration 009: Interview Transcripts and Flow Analysis
-- Stores mock interview transcripts and extracted structural patterns

-- Interview transcripts from various sources
CREATE TABLE IF NOT EXISTS interview_transcripts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Source metadata
    source_type TEXT NOT NULL CHECK (source_type IN ('youtube', 'podcast', 'mock_platform', 'curated', 'synthetic')),
    source_id TEXT,  -- video ID, episode ID, etc.
    source_url TEXT,
    source_title TEXT,

    -- Interview context
    job_role_id UUID REFERENCES job_roles(id) ON DELETE SET NULL,
    level_id UUID REFERENCES levels(id) ON DELETE SET NULL,
    company_style TEXT CHECK (company_style IN ('faang', 'startup', 'enterprise', 'consulting', 'general')),
    industry TEXT,

    -- Content
    full_transcript TEXT NOT NULL,
    duration_seconds INTEGER,
    language TEXT DEFAULT 'en',

    -- Quality metrics
    quality_score INTEGER CHECK (quality_score BETWEEN 1 AND 5),  -- Manual rating
    is_verified BOOLEAN DEFAULT false,  -- Human-verified structure

    -- Timestamps
    published_at TIMESTAMPTZ,
    collected_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Extracted interview flow structure
CREATE TABLE IF NOT EXISTS interview_flows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transcript_id UUID NOT NULL REFERENCES interview_transcripts(id) ON DELETE CASCADE,

    -- Interview metadata (extracted or inferred)
    total_questions INTEGER,
    duration_minutes INTEGER,
    interviewer_style TEXT,  -- 'structured', 'conversational', 'behavioral_heavy', 'technical_heavy'

    -- Section timing (as percentages of total duration)
    warmup_pct INTEGER DEFAULT 10,
    core_pct INTEGER DEFAULT 60,
    depth_pct INTEGER DEFAULT 20,
    wrapup_pct INTEGER DEFAULT 10,

    -- Category distribution (extracted counts)
    behavioral_count INTEGER DEFAULT 0,
    technical_count INTEGER DEFAULT 0,
    situational_count INTEGER DEFAULT 0,
    general_count INTEGER DEFAULT 0,

    -- Patterns observed
    avg_question_duration_seconds INTEGER,
    followup_frequency DECIMAL(3,2),  -- How often followups are used (0-1)
    transition_style TEXT,  -- 'abrupt', 'smooth', 'contextual'

    -- Quality
    extraction_confidence DECIMAL(3,2),  -- 0-1, how confident we are in extraction

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Individual segments from transcripts (question-answer pairs)
CREATE TABLE IF NOT EXISTS transcript_segments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transcript_id UUID NOT NULL REFERENCES interview_transcripts(id) ON DELETE CASCADE,
    flow_id UUID REFERENCES interview_flows(id) ON DELETE SET NULL,

    -- Position in interview
    segment_order INTEGER NOT NULL,
    section TEXT CHECK (section IN ('warmup', 'core', 'depth', 'wrapup', 'transition', 'unknown')),

    -- Content
    speaker TEXT CHECK (speaker IN ('interviewer', 'candidate', 'unknown')),
    content TEXT NOT NULL,

    -- If this is a question
    is_question BOOLEAN DEFAULT false,
    question_type TEXT CHECK (question_type IN ('behavioral', 'technical', 'situational', 'general', 'followup', 'clarification')),

    -- Timing
    start_time_seconds INTEGER,
    end_time_seconds INTEGER,
    duration_seconds INTEGER,

    -- Links to our question bank (if matched)
    matched_question_id UUID REFERENCES questions(id) ON DELETE SET NULL,
    match_confidence DECIMAL(3,2),

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Interview structure templates (learned from transcripts)
CREATE TABLE IF NOT EXISTS learned_interview_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- What this pattern applies to
    job_role_id UUID REFERENCES job_roles(id) ON DELETE SET NULL,
    level_id UUID REFERENCES levels(id) ON DELETE SET NULL,
    company_style TEXT,

    -- Pattern name and description
    pattern_name TEXT NOT NULL,
    description TEXT,

    -- Structure (JSONB for flexibility)
    structure JSONB NOT NULL,
    /*
    Example structure:
    {
        "sections": [
            {"name": "warmup", "duration_pct": 10, "question_types": ["general", "behavioral"], "typical_questions": 2},
            {"name": "core", "duration_pct": 55, "question_types": ["technical", "behavioral"], "typical_questions": 5},
            {"name": "depth", "duration_pct": 25, "question_types": ["situational", "technical"], "typical_questions": 3},
            {"name": "wrapup", "duration_pct": 10, "question_types": ["general"], "typical_questions": 1}
        ],
        "transitions": ["So moving on to...", "Now I'd like to discuss...", "Let's dive deeper into..."],
        "followup_triggers": ["Can you elaborate?", "Tell me more about...", "What was the outcome?"],
        "pacing": {"questions_per_10min": 3, "pause_between_questions_seconds": 5}
    }
    */

    -- Derived from how many transcripts
    sample_count INTEGER DEFAULT 1,

    -- Quality
    confidence_score DECIMAL(3,2),
    is_active BOOLEAN DEFAULT true,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Common interviewer phrases and transitions
CREATE TABLE IF NOT EXISTS interviewer_phrases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Phrase content
    phrase TEXT NOT NULL,
    phrase_type TEXT NOT NULL CHECK (phrase_type IN (
        'greeting', 'transition', 'followup', 'probe', 'clarification',
        'positive_feedback', 'neutral_feedback', 'time_check', 'closing'
    )),

    -- Context
    section TEXT CHECK (section IN ('warmup', 'core', 'depth', 'wrapup', 'any')),

    -- Usage stats
    occurrence_count INTEGER DEFAULT 1,

    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(phrase, phrase_type)
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_transcripts_role_level ON interview_transcripts(job_role_id, level_id);
CREATE INDEX IF NOT EXISTS idx_transcripts_source ON interview_transcripts(source_type);
CREATE INDEX IF NOT EXISTS idx_transcripts_quality ON interview_transcripts(quality_score) WHERE is_verified = true;
CREATE INDEX IF NOT EXISTS idx_flows_transcript ON interview_flows(transcript_id);
CREATE INDEX IF NOT EXISTS idx_segments_transcript ON transcript_segments(transcript_id);
CREATE INDEX IF NOT EXISTS idx_segments_order ON transcript_segments(transcript_id, segment_order);
CREATE INDEX IF NOT EXISTS idx_segments_questions ON transcript_segments(transcript_id) WHERE is_question = true;
CREATE INDEX IF NOT EXISTS idx_patterns_role_level ON learned_interview_patterns(job_role_id, level_id);
CREATE INDEX IF NOT EXISTS idx_phrases_type ON interviewer_phrases(phrase_type);

-- Full text search on transcripts
CREATE INDEX IF NOT EXISTS idx_transcripts_text_search ON interview_transcripts
    USING gin(to_tsvector('english', full_transcript));
