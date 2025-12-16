-- Migration 006: Seed Data
-- Initial job roles, categories, and sample interview questions

-- Insert question categories
INSERT INTO question_categories (name, description, weight, display_order) VALUES
('behavioral', 'Questions about past experiences using STAR format (Situation, Task, Action, Result)', 1.2, 1),
('technical', 'Role-specific technical knowledge and problem-solving questions', 1.0, 2),
('situational', 'Hypothetical scenarios to assess decision-making and problem-solving', 1.1, 3),
('general', 'Common questions about career goals, strengths, and self-assessment', 0.9, 4)
ON CONFLICT (name) DO NOTHING;

-- Insert job roles
INSERT INTO job_roles (name, description, industry, experience_level) VALUES
('Software Engineer', 'Design, develop, and maintain software applications and systems', 'Technology', 'mid'),
('Product Manager', 'Define product strategy, roadmap, and work with cross-functional teams', 'Technology', 'mid'),
('Data Scientist', 'Analyze complex data, build ML models, and derive business insights', 'Technology', 'mid'),
('Marketing Manager', 'Develop and execute marketing strategies and campaigns', 'Marketing', 'mid'),
('Sales Representative', 'Build client relationships and drive revenue through sales', 'Sales', 'entry'),
('Project Manager', 'Plan, execute, and close projects while managing teams and resources', 'Management', 'mid'),
('UX Designer', 'Design user experiences through research, wireframes, and prototypes', 'Design', 'mid'),
('Business Analyst', 'Analyze business processes and translate requirements into solutions', 'Business', 'mid'),
('Financial Analyst', 'Analyze financial data, create reports, and support decision-making', 'Finance', 'mid'),
('HR Manager', 'Manage recruitment, employee relations, and HR policies', 'Human Resources', 'mid'),
('Customer Success Manager', 'Ensure customer satisfaction and drive retention and growth', 'Customer Service', 'mid'),
('Operations Manager', 'Oversee daily operations and improve efficiency and processes', 'Operations', 'mid'),
('Account Executive', 'Manage client accounts and identify growth opportunities', 'Sales', 'mid'),
('Content Writer', 'Create engaging content for various platforms and audiences', 'Marketing', 'entry'),
('DevOps Engineer', 'Build and maintain CI/CD pipelines and cloud infrastructure', 'Technology', 'mid')
ON CONFLICT (name) DO NOTHING;

-- Insert behavioral questions (applicable to many roles)
INSERT INTO questions (job_role_id, category_id, question_text, question_type, difficulty, estimated_time_seconds, follow_up_questions, tags)
SELECT
    NULL as job_role_id,  -- NULL means applicable to all roles
    c.id as category_id,
    q.question_text,
    'behavioral' as question_type,
    q.difficulty,
    120 as estimated_time_seconds,
    q.follow_ups::jsonb as follow_up_questions,
    q.tags::text[] as tags
FROM question_categories c
CROSS JOIN (VALUES
    ('Tell me about a time you had to deal with a difficult coworker or team member.', 3, '["How did you approach the initial conversation?", "What was the outcome?", "What would you do differently?"]', ARRAY['conflict', 'teamwork', 'communication']),
    ('Describe a situation where you had to meet a tight deadline.', 3, '["How did you prioritize your tasks?", "What trade-offs did you make?", "Did you meet the deadline?"]', ARRAY['time-management', 'pressure', 'prioritization']),
    ('Tell me about a time you failed at something. How did you handle it?', 4, '["What did you learn from this experience?", "How did you bounce back?", "Have you faced similar situations since?"]', ARRAY['failure', 'learning', 'resilience']),
    ('Describe a project you''re most proud of and your role in it.', 2, '["What challenges did you face?", "How did you measure success?", "What would you do differently?"]', ARRAY['achievement', 'leadership', 'impact']),
    ('Tell me about a time you had to persuade someone to see things your way.', 3, '["What approach did you take?", "How did you handle their objections?", "What was the result?"]', ARRAY['influence', 'communication', 'negotiation']),
    ('Describe a situation where you had to learn something new quickly.', 3, '["What resources did you use?", "How did you apply the new knowledge?", "What was the outcome?"]', ARRAY['learning', 'adaptability', 'growth']),
    ('Tell me about a time you went above and beyond for a customer or stakeholder.', 3, '["What motivated you to go the extra mile?", "What was the impact?", "How did it affect the relationship?"]', ARRAY['customer-focus', 'initiative', 'service']),
    ('Describe a time when you had to make a decision with incomplete information.', 4, '["What information did you have?", "How did you mitigate the risks?", "Was it the right decision?"]', ARRAY['decision-making', 'uncertainty', 'judgment']),
    ('Tell me about a time you received constructive criticism. How did you respond?', 3, '["How did you feel initially?", "What changes did you make?", "What was the outcome?"]', ARRAY['feedback', 'growth', 'self-awareness']),
    ('Describe a situation where you had to work with a team to achieve a goal.', 2, '["What was your specific role?", "How did you handle disagreements?", "What was the result?"]', ARRAY['teamwork', 'collaboration', 'leadership'])
) AS q(question_text, difficulty, follow_ups, tags)
WHERE c.name = 'behavioral'
ON CONFLICT DO NOTHING;

-- Insert general questions
INSERT INTO questions (job_role_id, category_id, question_text, question_type, difficulty, estimated_time_seconds, follow_up_questions, tags)
SELECT
    NULL as job_role_id,
    c.id as category_id,
    q.question_text,
    'general' as question_type,
    q.difficulty,
    90 as estimated_time_seconds,
    q.follow_ups::jsonb as follow_up_questions,
    q.tags::text[] as tags
FROM question_categories c
CROSS JOIN (VALUES
    ('Tell me about yourself.', 2, '["What aspects of your background are most relevant to this role?", "What are you most passionate about?"]', ARRAY['introduction', 'background']),
    ('Why are you interested in this position?', 2, '["What specifically attracts you to this company?", "Where do you see yourself in 5 years?"]', ARRAY['motivation', 'career-goals']),
    ('What are your greatest strengths?', 2, '["Can you give me an example of how you''ve used this strength?", "How does this strength help you professionally?"]', ARRAY['self-awareness', 'strengths']),
    ('What is your biggest weakness?', 3, '["How are you working to improve this?", "Can you give an example of when this affected your work?"]', ARRAY['self-awareness', 'growth']),
    ('Where do you see yourself in 5 years?', 3, '["How does this role fit into your career plans?", "What skills do you want to develop?"]', ARRAY['career-goals', 'ambition']),
    ('Why are you leaving your current job?', 3, '["What would make you stay?", "What are you looking for in your next role?"]', ARRAY['motivation', 'career-transition']),
    ('What do you know about our company?', 2, '["What interests you most about our mission?", "How do you think you can contribute?"]', ARRAY['research', 'company-knowledge']),
    ('What are your salary expectations?', 3, '["What factors are most important to you in compensation?", "Are you flexible on this?"]', ARRAY['compensation', 'negotiation'])
) AS q(question_text, difficulty, follow_ups, tags)
WHERE c.name = 'general'
ON CONFLICT DO NOTHING;

-- Insert situational questions
INSERT INTO questions (job_role_id, category_id, question_text, context, question_type, difficulty, estimated_time_seconds, follow_up_questions, tags)
SELECT
    NULL as job_role_id,
    c.id as category_id,
    q.question_text,
    q.context,
    'situational' as question_type,
    q.difficulty,
    120 as estimated_time_seconds,
    q.follow_ups::jsonb as follow_up_questions,
    q.tags::text[] as tags
FROM question_categories c
CROSS JOIN (VALUES
    ('How would you handle a situation where two team members are in conflict?', 'You''re a team lead and two of your direct reports have been arguing frequently, affecting team morale.', 4, '["What would you do first?", "How would you ensure this doesn''t happen again?"]', ARRAY['conflict-resolution', 'leadership', 'management']),
    ('What would you do if you disagreed with your manager''s decision?', 'Your manager has made a decision that you believe is wrong and could negatively impact the project.', 4, '["How would you approach the conversation?", "What if they didn''t change their mind?"]', ARRAY['communication', 'professionalism', 'disagreement']),
    ('How would you prioritize multiple urgent tasks?', 'You have three urgent tasks all due today, and you can only complete two of them.', 3, '["How would you decide which to deprioritize?", "How would you communicate this to stakeholders?"]', ARRAY['prioritization', 'time-management', 'communication']),
    ('What would you do if you realized you made a significant mistake?', 'You discover that an error you made last week has caused a problem that''s now affecting customers.', 4, '["Who would you tell first?", "How would you prevent this in the future?"]', ARRAY['accountability', 'problem-solving', 'integrity']),
    ('How would you handle a project that''s falling behind schedule?', 'You''re halfway through a project and realize you won''t meet the original deadline.', 3, '["What options would you consider?", "How would you communicate this to stakeholders?"]', ARRAY['project-management', 'problem-solving', 'communication'])
) AS q(question_text, context, difficulty, follow_ups, tags)
WHERE c.name = 'situational'
ON CONFLICT DO NOTHING;

-- Insert default scoring rubrics for all questions
INSERT INTO scoring_rubrics (question_id, dimension, description, level_1_criteria, level_5_criteria, level_10_criteria, weight)
SELECT
    q.id,
    d.dimension,
    d.description,
    d.level_1,
    d.level_5,
    d.level_10,
    d.weight
FROM questions q
CROSS JOIN (VALUES
    ('communication', 'Clarity and articulation of response', 'Unclear, rambling, or difficult to follow', 'Generally clear with some filler words or tangents', 'Exceptionally clear, concise, and well-articulated', 1.0),
    ('relevance', 'How directly the answer addresses the question', 'Does not address the question or misses the point', 'Addresses the question but may lack focus', 'Directly and thoroughly addresses all aspects of the question', 1.2),
    ('depth', 'Level of detail and thoroughness', 'Superficial with no meaningful details', 'Provides adequate detail but could go deeper', 'Comprehensive with rich, meaningful details', 1.0),
    ('examples', 'Quality and specificity of examples provided', 'No examples or only vague references', 'Provides examples but lacks specificity', 'Provides specific, relevant, and impactful examples', 1.1),
    ('structure', 'Organization of the response (STAR format for behavioral)', 'Disorganized or stream of consciousness', 'Some structure but could be better organized', 'Well-structured following STAR or appropriate format', 0.9)
) AS d(dimension, description, level_1, level_5, level_10, weight)
WHERE NOT EXISTS (
    SELECT 1 FROM scoring_rubrics sr WHERE sr.question_id = q.id AND sr.dimension = d.dimension
);
