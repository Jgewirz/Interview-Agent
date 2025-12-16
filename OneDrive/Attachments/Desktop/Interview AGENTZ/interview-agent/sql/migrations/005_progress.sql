-- Migration 005: Progress Tracking and Weak Area Detection
-- Tracks user progress per category and enables adaptive learning

-- User progress per category (for weak area detection)
CREATE TABLE IF NOT EXISTS user_category_progress (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    category_id UUID REFERENCES question_categories(id) ON DELETE CASCADE,

    -- Aggregate scores
    total_questions_answered INTEGER DEFAULT 0,
    average_score DECIMAL(4,2),
    recent_score DECIMAL(4,2),  -- Average of last 5 questions
    best_score DECIMAL(4,2),

    -- Trend direction
    trend TEXT CHECK (trend IN ('improving', 'stable', 'declining')),

    -- Dimension-specific weakness tracking
    weakest_dimension TEXT,
    dimension_scores JSONB DEFAULT '{}',  -- {"communication": 7.2, "depth": 5.1, ...}

    -- Timestamps
    last_practice_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, category_id)
);

-- Daily progress snapshots (for charts and trends)
CREATE TABLE IF NOT EXISTS progress_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,

    -- Snapshot date
    snapshot_date DATE NOT NULL,

    -- Overall stats for the day
    overall_score DECIMAL(4,2),
    questions_practiced INTEGER DEFAULT 0,
    sessions_completed INTEGER DEFAULT 0,
    total_practice_time_seconds INTEGER DEFAULT 0,

    -- Per-category scores
    category_scores JSONB DEFAULT '{}',  -- {"behavioral": 7.5, "technical": 6.2}

    -- Per-dimension scores
    dimension_scores JSONB DEFAULT '{}',  -- {"communication": 8.0, "relevance": 7.5}

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, snapshot_date)
);

-- User achievements/milestones (gamification)
CREATE TABLE IF NOT EXISTS user_achievements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,

    achievement_type TEXT NOT NULL,  -- 'first_interview', 'streak_7_days', 'score_above_8', etc.
    achievement_data JSONB DEFAULT '{}',
    earned_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(user_id, achievement_type)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_user_category_progress_user ON user_category_progress(user_id);
CREATE INDEX IF NOT EXISTS idx_user_category_progress_weak ON user_category_progress(user_id, average_score ASC);
CREATE INDEX IF NOT EXISTS idx_progress_history_user_date ON progress_history(user_id, snapshot_date DESC);
CREATE INDEX IF NOT EXISTS idx_user_achievements_user ON user_achievements(user_id);

-- Apply updated_at trigger
DROP TRIGGER IF EXISTS update_user_category_progress_updated_at ON user_category_progress;
CREATE TRIGGER update_user_category_progress_updated_at
    BEFORE UPDATE ON user_category_progress
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
