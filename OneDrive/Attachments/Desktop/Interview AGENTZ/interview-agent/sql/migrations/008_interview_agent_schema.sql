-- Migration 008: Interview Agent Schema Enhancements
-- Adds levels, question targeting, role templates, and rubric metadata for interview agent

-- Career levels table
CREATE TABLE IF NOT EXISTS levels (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT,
    years_experience_min INTEGER DEFAULT 0,
    years_experience_max INTEGER,
    difficulty_min INTEGER DEFAULT 1,
    difficulty_max INTEGER DEFAULT 5,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Question targeting: maps questions to specific role+level combinations with weight
CREATE TABLE IF NOT EXISTS question_targets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    job_role_id UUID REFERENCES job_roles(id) ON DELETE CASCADE,
    level_id UUID REFERENCES levels(id) ON DELETE CASCADE,
    weight DECIMAL(3,2) DEFAULT 1.0,  -- Higher weight = more likely to be selected
    is_required BOOLEAN DEFAULT false, -- Must include in interview for this role+level
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(question_id, job_role_id, level_id)
);

-- Normalized tags table
CREATE TABLE IF NOT EXISTS tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tag TEXT NOT NULL UNIQUE,
    category TEXT,  -- 'skill', 'competency', 'topic', 'company'
    description TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Question-tag relationship (many-to-many)
CREATE TABLE IF NOT EXISTS question_tags (
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (question_id, tag_id)
);

-- Role templates: defines category mix for each role
CREATE TABLE IF NOT EXISTS role_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_role_id UUID REFERENCES job_roles(id) ON DELETE CASCADE,
    level_id UUID REFERENCES levels(id) ON DELETE CASCADE,
    category_slug TEXT NOT NULL,  -- 'behavioral', 'technical', 'situational', 'general'
    percentage INTEGER NOT NULL CHECK (percentage >= 0 AND percentage <= 100),
    notes TEXT,  -- e.g., "system_design for senior+"
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(job_role_id, level_id, category_slug)
);

-- Followups table (normalized from JSONB)
CREATE TABLE IF NOT EXISTS followups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    followup_text TEXT NOT NULL,
    trigger_condition TEXT,  -- 'shallow_answer', 'missing_detail', 'probe_depth'
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Add new columns to questions table for rubric signals
ALTER TABLE questions ADD COLUMN IF NOT EXISTS rubric_good_signals JSONB DEFAULT '[]';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS rubric_red_flags JSONB DEFAULT '[]';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS time_minutes INTEGER DEFAULT 2;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS source_name TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS source_url TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS expected_depth_by_level JSONB DEFAULT '{}';

-- Add slug column to job_roles for URL-friendly identifiers
ALTER TABLE job_roles ADD COLUMN IF NOT EXISTS slug TEXT;

-- Update existing job roles with slugs
UPDATE job_roles SET slug =
    CASE name
        WHEN 'Software Engineer' THEN 'software_eng'
        WHEN 'Product Manager' THEN 'pm'
        WHEN 'Data Scientist' THEN 'data_scientist'
        WHEN 'Marketing Manager' THEN 'marketing_mgr'
        WHEN 'Sales Representative' THEN 'sdr'
        WHEN 'Project Manager' THEN 'project_mgr'
        WHEN 'UX Designer' THEN 'ux_designer'
        WHEN 'Business Analyst' THEN 'business_analyst'
        WHEN 'Financial Analyst' THEN 'financial_analyst'
        WHEN 'HR Manager' THEN 'hr_manager'
        WHEN 'Customer Success Manager' THEN 'csm'
        WHEN 'Operations Manager' THEN 'ops_manager'
        WHEN 'Account Executive' THEN 'ae'
        WHEN 'Content Writer' THEN 'content_writer'
        WHEN 'DevOps Engineer' THEN 'devops_eng'
        ELSE LOWER(REPLACE(name, ' ', '_'))
    END
WHERE slug IS NULL;

-- Add unique constraint after populating
ALTER TABLE job_roles DROP CONSTRAINT IF EXISTS job_roles_slug_key;
ALTER TABLE job_roles ADD CONSTRAINT job_roles_slug_key UNIQUE (slug);

-- Insert career levels
INSERT INTO levels (slug, name, description, years_experience_min, years_experience_max, difficulty_min, difficulty_max, display_order) VALUES
('intern', 'Intern', 'Learning fundamentals, shadowing, small tasks', 0, 0, 1, 2, 1),
('junior', 'Junior', 'Entry-level, needs guidance, executes defined tasks', 0, 2, 1, 3, 2),
('mid', 'Mid-Level', 'Independent contributor, owns projects, standard complexity', 2, 5, 2, 4, 3),
('senior', 'Senior', 'Technical leadership, system design, mentors others', 5, 10, 3, 5, 4),
('staff', 'Staff', 'Cross-team influence, architecture, strategic thinking', 8, 15, 4, 5, 5),
('principal', 'Principal', 'Organization-wide impact, thought leadership', 10, NULL, 4, 5, 6),
('manager', 'Manager', 'People leadership, team building, performance management', 3, NULL, 3, 5, 7),
('director', 'Director', 'Department leadership, org design, executive stakeholders', 7, NULL, 4, 5, 8)
ON CONFLICT (slug) DO NOTHING;

-- Insert default role templates for Software Engineer
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    -- Junior Software Engineer
    ('junior', 'behavioral', 20, 'Focus on teamwork, learning'),
    ('junior', 'technical', 60, 'Fundamentals: data structures, algorithms'),
    ('junior', 'situational', 15, 'Simple scenarios'),
    ('junior', 'general', 5, 'Motivation, growth'),

    -- Mid Software Engineer
    ('mid', 'behavioral', 15, 'Ownership, teamwork'),
    ('mid', 'technical', 55, 'Coding, debugging, API design'),
    ('mid', 'situational', 25, 'Trade-offs, system design basics'),
    ('mid', 'general', 5, NULL),

    -- Senior Software Engineer
    ('senior', 'behavioral', 15, 'Leadership, conflict resolution'),
    ('senior', 'technical', 35, 'Deep technical, debugging'),
    ('senior', 'situational', 45, 'System design, architecture'),
    ('senior', 'general', 5, NULL),

    -- Staff Software Engineer
    ('staff', 'behavioral', 20, 'Influence, leadership at scale'),
    ('staff', 'technical', 25, 'Architecture decisions'),
    ('staff', 'situational', 50, 'Cross-team systems, strategy'),
    ('staff', 'general', 5, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'software_eng' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for Product Manager
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('junior', 'behavioral', 25, 'Collaboration, communication'),
    ('junior', 'technical', 25, 'Metrics, data interpretation'),
    ('junior', 'situational', 40, 'Product sense, prioritization'),
    ('junior', 'general', 10, NULL),

    ('mid', 'behavioral', 25, 'Leadership, stakeholder mgmt'),
    ('mid', 'technical', 20, 'Analytics, experimentation'),
    ('mid', 'situational', 45, 'Product strategy, tradeoffs'),
    ('mid', 'general', 10, NULL),

    ('senior', 'behavioral', 25, 'Exec communication, influence'),
    ('senior', 'technical', 15, 'Technical depth for roadmap'),
    ('senior', 'situational', 55, 'Strategy, vision, market'),
    ('senior', 'general', 5, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'pm' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for SDR (Sales Development Rep)
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('junior', 'behavioral', 20, 'Resilience, coachability'),
    ('junior', 'technical', 15, 'CRM, sales tools'),
    ('junior', 'situational', 55, 'Roleplay, objection handling'),
    ('junior', 'general', 10, NULL),

    ('mid', 'behavioral', 20, 'Teamwork, goal orientation'),
    ('mid', 'technical', 15, 'Pipeline analytics'),
    ('mid', 'situational', 55, 'Complex objections, qualification'),
    ('mid', 'general', 10, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'sdr' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for Account Executive
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('mid', 'behavioral', 20, 'Customer focus, persistence'),
    ('mid', 'technical', 15, 'Product knowledge, CRM'),
    ('mid', 'situational', 55, 'Negotiation, complex deals'),
    ('mid', 'general', 10, NULL),

    ('senior', 'behavioral', 20, 'Leadership, mentoring'),
    ('senior', 'technical', 10, 'Enterprise sales process'),
    ('senior', 'situational', 60, 'Strategic accounts, C-level'),
    ('senior', 'general', 10, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'ae' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for Data Scientist
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('junior', 'behavioral', 20, 'Learning, collaboration'),
    ('junior', 'technical', 55, 'SQL, Python, statistics basics'),
    ('junior', 'situational', 20, 'Data cleaning, simple analysis'),
    ('junior', 'general', 5, NULL),

    ('mid', 'behavioral', 15, 'Communication with stakeholders'),
    ('mid', 'technical', 45, 'ML models, experimentation'),
    ('mid', 'situational', 35, 'Business problems to data solutions'),
    ('mid', 'general', 5, NULL),

    ('senior', 'behavioral', 15, 'Influence, mentoring'),
    ('senior', 'technical', 35, 'Advanced ML, architecture'),
    ('senior', 'situational', 45, 'Strategy, org-wide impact'),
    ('senior', 'general', 5, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'data_scientist' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for UX Designer
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('junior', 'behavioral', 20, 'Collaboration, feedback'),
    ('junior', 'technical', 40, 'Tools, wireframing, visual design'),
    ('junior', 'situational', 35, 'Design critiques, iteration'),
    ('junior', 'general', 5, NULL),

    ('mid', 'behavioral', 20, 'User advocacy, stakeholder mgmt'),
    ('mid', 'technical', 30, 'Research methods, prototyping'),
    ('mid', 'situational', 45, 'Design systems, complex flows'),
    ('mid', 'general', 5, NULL),

    ('senior', 'behavioral', 20, 'Leadership, influence'),
    ('senior', 'technical', 20, 'Design strategy'),
    ('senior', 'situational', 55, 'Org-wide design, vision'),
    ('senior', 'general', 5, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'ux_designer' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Insert templates for Operations Manager
INSERT INTO role_templates (job_role_id, level_id, category_slug, percentage, notes)
SELECT jr.id, l.id, t.category_slug, t.percentage, t.notes
FROM job_roles jr
CROSS JOIN levels l
CROSS JOIN (VALUES
    ('mid', 'behavioral', 25, 'Leadership, team management'),
    ('mid', 'technical', 20, 'Process improvement, tools'),
    ('mid', 'situational', 45, 'Problem solving, efficiency'),
    ('mid', 'general', 10, NULL),

    ('senior', 'behavioral', 25, 'Executive presence, influence'),
    ('senior', 'technical', 15, 'Strategy, metrics'),
    ('senior', 'situational', 50, 'Org design, transformation'),
    ('senior', 'general', 10, NULL)
) AS t(level_slug, category_slug, percentage, notes)
WHERE jr.slug = 'ops_manager' AND l.slug = t.level_slug
ON CONFLICT (job_role_id, level_id, category_slug) DO NOTHING;

-- Migrate existing followups from JSONB to normalized table
INSERT INTO followups (question_id, followup_text, display_order)
SELECT
    q.id,
    followup_item.value::text,
    followup_item.ordinality - 1
FROM questions q
CROSS JOIN LATERAL jsonb_array_elements_text(q.follow_up_questions) WITH ORDINALITY AS followup_item(value, ordinality)
WHERE jsonb_array_length(q.follow_up_questions) > 0
ON CONFLICT DO NOTHING;

-- Migrate existing tags to normalized tables
INSERT INTO tags (tag, category)
SELECT DISTINCT unnest(tags), 'topic'
FROM questions
WHERE array_length(tags, 1) > 0
ON CONFLICT (tag) DO NOTHING;

INSERT INTO question_tags (question_id, tag_id)
SELECT q.id, t.id
FROM questions q
CROSS JOIN LATERAL unnest(q.tags) AS tag_value
JOIN tags t ON t.tag = tag_value
ON CONFLICT DO NOTHING;

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_levels_slug ON levels(slug);
CREATE INDEX IF NOT EXISTS idx_job_roles_slug ON job_roles(slug);
CREATE INDEX IF NOT EXISTS idx_question_targets_role_level ON question_targets(job_role_id, level_id);
CREATE INDEX IF NOT EXISTS idx_question_targets_question ON question_targets(question_id);
CREATE INDEX IF NOT EXISTS idx_role_templates_role_level ON role_templates(job_role_id, level_id);
CREATE INDEX IF NOT EXISTS idx_followups_question ON followups(question_id);
CREATE INDEX IF NOT EXISTS idx_question_tags_question ON question_tags(question_id);
CREATE INDEX IF NOT EXISTS idx_question_tags_tag ON question_tags(tag_id);
CREATE INDEX IF NOT EXISTS idx_tags_tag ON tags(tag);

-- Full-text search index on question_text for semantic matching
CREATE INDEX IF NOT EXISTS idx_questions_text_search ON questions USING gin(to_tsvector('english', question_text));
