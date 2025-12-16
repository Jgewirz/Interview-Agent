-- Migration 004: Responses and Scores
-- User answers and AI-generated scores per dimension

-- Individual question responses
CREATE TABLE IF NOT EXISTS responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES interview_sessions(id) ON DELETE CASCADE,
    question_id UUID REFERENCES questions(id),

    -- Response order in session
    question_order INTEGER NOT NULL,

    -- User's answer
    transcribed_text TEXT NOT NULL,
    audio_url TEXT,  -- Optional: S3/storage URL for audio recording
    response_duration_seconds INTEGER,

    -- Timestamps
    asked_at TIMESTAMPTZ DEFAULT NOW(),
    answered_at TIMESTAMPTZ,

    -- Follow-up questions asked (JSONB array)
    follow_ups_asked JSONB DEFAULT '[]',

    -- Overall score for this response (1-10)
    overall_score DECIMAL(4,2),

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Detailed scores per response per dimension
CREATE TABLE IF NOT EXISTS response_scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    response_id UUID REFERENCES responses(id) ON DELETE CASCADE,

    -- Dimension being scored
    dimension TEXT NOT NULL,  -- 'communication', 'relevance', 'depth', 'examples', 'structure'

    -- Score (1-10)
    score INTEGER CHECK (score BETWEEN 1 AND 10),

    -- AI feedback for this dimension
    feedback TEXT,

    -- Specific highlights (what was good) - JSONB array of strings
    highlights JSONB DEFAULT '[]',

    -- Specific areas for improvement - JSONB array of strings
    improvements JSONB DEFAULT '[]',

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for fast lookups
CREATE INDEX IF NOT EXISTS idx_responses_session ON responses(session_id, question_order);
CREATE INDEX IF NOT EXISTS idx_responses_question ON responses(question_id);
CREATE INDEX IF NOT EXISTS idx_response_scores_response ON response_scores(response_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_response_scores_unique ON response_scores(response_id, dimension);

-- Ensure we don't duplicate responses for same question in same session
CREATE UNIQUE INDEX IF NOT EXISTS idx_responses_session_order ON responses(session_id, question_order);
