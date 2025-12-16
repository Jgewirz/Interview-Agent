-- Migration 003: Users and Interview Sessions
-- User accounts and interview session tracking

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Authentication
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,

    -- Profile info
    full_name TEXT,
    target_job_role_id UUID REFERENCES job_roles(id),

    -- Subscription tier
    subscription_tier TEXT DEFAULT 'free' CHECK (subscription_tier IN ('free', 'pro', 'enterprise')),

    -- Account status
    is_active BOOLEAN DEFAULT true,
    email_verified BOOLEAN DEFAULT false,

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    last_login_at TIMESTAMPTZ
);

-- Interview sessions
CREATE TABLE IF NOT EXISTS interview_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    job_role_id UUID REFERENCES job_roles(id),

    -- Session timing
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,

    -- Session status
    status TEXT DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'abandoned')),

    -- Session config
    question_count INTEGER DEFAULT 5,
    focus_categories UUID[] DEFAULT '{}',
    focus_weak_areas BOOLEAN DEFAULT true,

    -- Overall session scores (calculated after completion)
    overall_score DECIMAL(4,2),
    communication_score DECIMAL(4,2),
    relevance_score DECIMAL(4,2),
    depth_score DECIMAL(4,2),
    examples_score DECIMAL(4,2),
    structure_score DECIMAL(4,2),

    -- AI-generated summary
    ai_summary TEXT,
    improvement_suggestions JSONB DEFAULT '[]',

    -- Metadata
    questions_asked INTEGER DEFAULT 0,
    current_question_index INTEGER DEFAULT 0,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_sessions_user ON interview_sessions(user_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON interview_sessions(status) WHERE status = 'in_progress';
CREATE INDEX IF NOT EXISTS idx_sessions_job_role ON interview_sessions(job_role_id);

-- Apply updated_at trigger to users
DROP TRIGGER IF EXISTS update_users_updated_at ON users;
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
