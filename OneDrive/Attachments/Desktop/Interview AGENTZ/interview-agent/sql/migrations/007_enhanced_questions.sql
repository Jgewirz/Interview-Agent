-- Migration 007: Enhanced Questions Schema
-- Adds richer metadata for industry-specific questions, STAR scoring, and coaching

-- Add new columns to questions table
ALTER TABLE questions ADD COLUMN IF NOT EXISTS industry TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS what_interviewer_looks_for TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS ideal_answer_elements JSONB DEFAULT '[]';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS red_flags JSONB DEFAULT '[]';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS probe_questions JSONB DEFAULT '[]';
ALTER TABLE questions ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS company TEXT;
ALTER TABLE questions ADD COLUMN IF NOT EXISTS competency TEXT;

-- Create industries table
CREATE TABLE IF NOT EXISTS industries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    common_roles TEXT[] DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create scoring_templates table for STAR rubrics
CREATE TABLE IF NOT EXISTS scoring_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    template_type TEXT CHECK (template_type IN ('star_component', 'communication', 'competency')),
    dimension TEXT NOT NULL,
    weight DECIMAL(3,2) DEFAULT 1.0,
    level_1_criteria TEXT,
    level_3_criteria TEXT,
    level_5_criteria TEXT,
    level_7_criteria TEXT,
    level_10_criteria TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create interview_coaching table for best practices
CREATE TABLE IF NOT EXISTS interview_coaching (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    coaching_type TEXT CHECK (coaching_type IN ('best_practice', 'common_mistake', 'recovery_strategy')),
    category TEXT,
    title TEXT NOT NULL,
    description TEXT,
    content JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert industries
INSERT INTO industries (name, description, common_roles) VALUES
('Healthcare', 'Medical and healthcare services', ARRAY['Nurse', 'Physician', 'Healthcare Administrator', 'Medical Assistant']),
('Finance', 'Banking, investment, and financial services', ARRAY['Financial Analyst', 'Investment Banking Analyst', 'Accountant', 'Risk Manager']),
('Technology', 'Software, IT, and tech companies', ARRAY['Software Engineer', 'Product Manager', 'Data Scientist', 'DevOps Engineer']),
('Legal', 'Law firms and legal services', ARRAY['Attorney', 'Paralegal', 'Legal Assistant']),
('Education', 'Schools, universities, and educational services', ARRAY['Teacher', 'School Administrator', 'Professor', 'Education Coordinator']),
('Hospitality', 'Hotels, restaurants, and tourism', ARRAY['Hotel Manager', 'Restaurant Manager', 'Customer Service Representative']),
('Manufacturing', 'Production and industrial operations', ARRAY['Industrial Engineer', 'Quality Engineer', 'Operations Manager', 'Production Supervisor']),
('Retail', 'Consumer retail and e-commerce', ARRAY['Retail Sales Associate', 'Retail Manager', 'Store Manager', 'Merchandiser']),
('Construction', 'Building and construction trades', ARRAY['Project Manager', 'Electrician', 'Site Supervisor', 'Safety Manager']),
('Government', 'Public sector and government services', ARRAY['Government Employee', 'Policy Analyst', 'Public Administrator']),
('Nonprofit', 'Charitable and social service organizations', ARRAY['Nonprofit Manager', 'Social Worker', 'Program Coordinator', 'Fundraiser']),
('Real Estate', 'Property sales and management', ARRAY['Real Estate Agent', 'Property Manager', 'Real Estate Broker']),
('Media', 'Journalism, PR, and communications', ARRAY['Journalist', 'PR Specialist', 'Content Writer', 'Communications Manager']),
('Logistics', 'Supply chain and transportation', ARRAY['Supply Chain Manager', 'Logistics Manager', 'Warehouse Manager'])
ON CONFLICT (name) DO NOTHING;

-- Insert STAR scoring templates
INSERT INTO scoring_templates (name, template_type, dimension, weight, level_1_criteria, level_5_criteria, level_10_criteria) VALUES
('STAR-Situation', 'star_component', 'Situation/Context', 0.15,
 'No context provided or completely irrelevant situation',
 'Basic context provided but lacks specificity about stakeholders or constraints',
 'Vivid, compelling context that immediately engages listener and establishes clear stakes'),
('STAR-Task', 'star_component', 'Task/Challenge', 0.20,
 'No clear task or challenge identified',
 'Task is clear but does not convey difficulty or significance',
 'Compelling challenge that demonstrates significant responsibility and clear success criteria'),
('STAR-Action', 'star_component', 'Action', 0.35,
 'No specific actions described or only describes what the team did',
 'Some specific actions but missing key steps or rationale for choices',
 'Detailed, thoughtful actions showing initiative, problem-solving, and leadership with clear reasoning'),
('STAR-Result', 'star_component', 'Result/Impact', 0.30,
 'No results mentioned or results unrelated to actions',
 'Some results but missing quantification or broader impact',
 'Compelling results with specific metrics, broader organizational impact, and lessons learned'),
('Comm-Clarity', 'communication', 'Clarity', 0.25,
 'Rambling, disorganized, very hard to follow',
 'Generally clear but some filler words or minor tangents',
 'Exceptionally clear, concise, and engaging throughout'),
('Comm-Conciseness', 'communication', 'Conciseness', 0.20,
 'Extremely long-winded, never gets to the point',
 'Adequate length but could be more efficient',
 'Perfect length - comprehensive but not a word wasted'),
('Comm-Confidence', 'communication', 'Confidence', 0.20,
 'Extremely nervous, undermines credibility of story',
 'Reasonably confident with occasional uncertainty',
 'Perfectly balanced confidence - assured but humble'),
('Comm-Authenticity', 'communication', 'Authenticity', 0.20,
 'Obviously rehearsed script or clearly fabricated',
 'Generally authentic but some parts feel rehearsed',
 'Deeply authentic with appropriate vulnerability and honesty')
ON CONFLICT DO NOTHING;

-- Indexes
CREATE INDEX IF NOT EXISTS idx_questions_industry ON questions(industry);
CREATE INDEX IF NOT EXISTS idx_questions_company ON questions(company);
CREATE INDEX IF NOT EXISTS idx_questions_competency ON questions(competency);
CREATE INDEX IF NOT EXISTS idx_scoring_templates_type ON scoring_templates(template_type);
