-- Migration 002: Questions, Scoring Rubrics, and Ideal Answers
-- Core interview question content and evaluation criteria

-- Interview questions table
CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_role_id UUID REFERENCES job_roles(id) ON DELETE CASCADE,
    category_id UUID REFERENCES question_categories(id) ON DELETE SET NULL,

    -- Question content
    question_text TEXT NOT NULL,
    context TEXT,  -- Optional scenario/context for situational questions

    -- Question metadata
    difficulty INTEGER CHECK (difficulty BETWEEN 1 AND 5) DEFAULT 3,
    estimated_time_seconds INTEGER DEFAULT 120,
    question_type TEXT CHECK (question_type IN ('behavioral', 'technical', 'situational', 'general')) DEFAULT 'behavioral',

    -- Follow-up questions (JSONB array)
    follow_up_questions JSONB DEFAULT '[]',

    -- Probing questions (when user gives incomplete answer)
    probe_questions JSONB DEFAULT '[]',

    -- Tags for filtering
    tags TEXT[] DEFAULT '{}',

    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Scoring rubrics for evaluating responses
CREATE TABLE IF NOT EXISTS scoring_rubrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,

    -- Scoring dimension
    dimension TEXT NOT NULL,  -- 'communication', 'relevance', 'depth', 'examples', 'structure'
    description TEXT,

    -- Criteria per score level (1-10)
    level_1_criteria TEXT,   -- Poor
    level_3_criteria TEXT,   -- Below Average
    level_5_criteria TEXT,   -- Average
    level_7_criteria TEXT,   -- Good
    level_10_criteria TEXT,  -- Excellent

    -- Weight for this dimension in overall score
    weight DECIMAL(3,2) DEFAULT 1.0,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Ideal/example answers for GPT context
CREATE TABLE IF NOT EXISTS ideal_answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES questions(id) ON DELETE CASCADE,

    -- STAR format components
    situation_example TEXT,
    task_example TEXT,
    action_example TEXT,
    result_example TEXT,

    -- Full ideal answer text
    full_answer TEXT,

    -- Expected score for this answer
    expected_score INTEGER CHECK (expected_score BETWEEN 1 AND 10),

    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_questions_job_role ON questions(job_role_id) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_questions_category ON questions(category_id);
CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty);
CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(question_type);
CREATE INDEX IF NOT EXISTS idx_scoring_rubrics_question ON scoring_rubrics(question_id);
CREATE INDEX IF NOT EXISTS idx_ideal_answers_question ON ideal_answers(question_id);

-- Apply updated_at trigger
DROP TRIGGER IF EXISTS update_questions_updated_at ON questions;
CREATE TRIGGER update_questions_updated_at
    BEFORE UPDATE ON questions
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
