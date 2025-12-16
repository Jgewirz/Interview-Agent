-- Migration 014: Healthcare-Specific Guardrail Rules
-- Adds detailed guardrails for healthcare roles (Medical Assistant, RN, Physician, etc.)

-- ============================================================================
-- HEALTHCARE SECTOR INTERVIEW GUARDRAILS
-- ============================================================================
INSERT INTO interview_guardrails (sector_slug, role_slug, level_slug, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

-- Healthcare universal rules
('healthcare', NULL, NULL, 'required_competency',
 '{"competency": "patient_care", "min_count": 2}',
 'healthcare_patient_focus', 'Healthcare roles must assess patient care abilities',
 'Healthcare interviews must include at least 2 questions assessing patient care and safety', 'error', 5),

('healthcare', NULL, NULL, 'required_competency',
 '{"competency": "attention_to_detail", "min_count": 1}',
 'healthcare_attention_detail', 'Healthcare requires precision',
 'Healthcare interviews must assess attention to detail for accurate documentation and medication safety', 'error', 10),

('healthcare', NULL, NULL, 'required_topic',
 '{"tags": ["compliance", "hipaa", "safety", "regulations"], "min_count": 1}',
 'healthcare_compliance', 'Healthcare must assess compliance awareness',
 'Healthcare interviews must include compliance/regulatory awareness assessment (HIPAA, safety protocols)', 'error', 15),

('healthcare', NULL, NULL, 'required_topic',
 '{"tags": ["communication", "patient_communication", "team_communication"], "min_count": 2}',
 'healthcare_communication', 'Healthcare requires strong communication assessment',
 'Healthcare interviews must assess communication with patients AND healthcare team', 'error', 10),

-- Medical Assistant specific rules
('healthcare', 'medical_assistant', NULL, 'required_topic',
 '{"tags": ["vitals", "vital_signs", "rooming", "patient_intake"], "min_count": 2}',
 'ma_clinical_tasks', 'Medical assistants must demonstrate clinical task proficiency',
 'MA interviews must assess proficiency in vitals, rooming patients, and clinical intake procedures', 'error', 5),

('healthcare', 'medical_assistant', NULL, 'required_topic',
 '{"tags": ["emr", "ehr", "documentation", "charting"], "min_count": 1}',
 'ma_documentation', 'Medical assistants must demonstrate documentation skills',
 'MA interviews must assess EMR/EHR documentation and charting accuracy', 'error', 10),

('healthcare', 'medical_assistant', NULL, 'required_competency',
 '{"competency": "multitasking", "min_count": 1}',
 'ma_multitasking', 'MAs must handle multiple patients/tasks',
 'MA interviews must assess ability to prioritize and handle multiple patients during busy clinic flow', 'warning', 20),

('healthcare', 'medical_assistant', 'mid', 'required_topic',
 '{"tags": ["patient_distress", "escalation", "clinical_judgment"], "min_count": 1}',
 'ma_mid_judgment', 'Mid-level MAs need clinical judgment assessment',
 'Mid-level MA interviews must assess ability to recognize patient distress and escalate appropriately', 'error', 5),

-- Registered Nurse specific rules
('healthcare', 'registered_nurse', NULL, 'required_topic',
 '{"tags": ["patient_assessment", "nursing_assessment", "head_to_toe"], "min_count": 2}',
 'rn_assessment', 'RNs must demonstrate assessment skills',
 'RN interviews must include questions about patient assessment methodology', 'error', 5),

('healthcare', 'registered_nurse', NULL, 'required_topic',
 '{"tags": ["medication", "medication_administration", "five_rights"], "min_count": 1}',
 'rn_medication', 'RNs must demonstrate medication safety',
 'RN interviews must assess medication administration knowledge and safety practices', 'error', 5),

('healthcare', 'registered_nurse', NULL, 'required_competency',
 '{"competency": "clinical_judgment", "min_count": 2}',
 'rn_clinical_judgment', 'RNs require strong clinical judgment',
 'RN interviews must assess clinical reasoning and nursing judgment', 'error', 5),

('healthcare', 'registered_nurse', 'senior', 'required_competency',
 '{"competency": "leadership", "min_count": 1}',
 'senior_rn_leadership', 'Senior RNs must demonstrate leadership',
 'Senior RN interviews must assess charge nurse/preceptor capabilities', 'error', 10),

('healthcare', 'registered_nurse', 'senior', 'required_topic',
 '{"tags": ["code_response", "rapid_response", "emergency", "critical_care"], "min_count": 1}',
 'senior_rn_emergency', 'Senior RNs must handle emergencies',
 'Senior RN interviews must assess emergency response and critical care decision-making', 'error', 5),

-- Physician specific rules
('healthcare', 'physician', NULL, 'required_category',
 '{"category": "technical", "min_percentage": 40}',
 'physician_technical', 'Physicians require heavy technical assessment',
 'Physician interviews must include at least 40% technical/clinical questions', 'error', 5),

('healthcare', 'physician', NULL, 'required_topic',
 '{"tags": ["differential_diagnosis", "clinical_decision", "treatment_plan"], "min_count": 2}',
 'physician_clinical_reasoning', 'Physicians must demonstrate clinical reasoning',
 'Physician interviews must assess diagnostic reasoning and treatment planning', 'error', 5),

('healthcare', 'physician', NULL, 'required_competency',
 '{"competency": "communication", "min_count": 2}',
 'physician_communication', 'Physicians must communicate effectively',
 'Physician interviews must assess patient communication and informed consent discussions', 'error', 10),

-- Difficulty ranges by level
('healthcare', NULL, 'junior', 'difficulty_range',
 '{"min": 1, "max": 3}',
 'junior_healthcare_difficulty', 'Junior healthcare difficulty range',
 'Junior level healthcare questions should be difficulty 1-3 focusing on protocols and basic care', 'warning', 50),

('healthcare', NULL, 'senior', 'difficulty_range',
 '{"min": 3, "max": 5}',
 'senior_healthcare_difficulty', 'Senior healthcare difficulty range',
 'Senior healthcare questions should be difficulty 3-5 with complex scenarios and decision-making', 'warning', 50)

ON CONFLICT (sector_slug, role_slug, level_slug, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- HEALTHCARE EVALUATION GUARDRAILS
-- ============================================================================
INSERT INTO evaluation_guardrails (sector_slug, role_slug, level_slug, question_category, rule_type, rule_config, rule_name, rule_description, violation_message, severity, priority) VALUES

-- Healthcare evaluation rules
('healthcare', NULL, NULL, NULL, 'required_signal',
 '{"signals": ["patient_safety", "safety_awareness", "patient_first"], "min_count": 1}',
 'healthcare_safety_signal', 'Healthcare responses must show safety awareness',
 'Healthcare responses should demonstrate patient safety as a priority', 'warning', 10),

('healthcare', NULL, NULL, 'behavioral', 'required_signal',
 '{"signals": ["specific_patient_scenario", "clinical_context", "outcome_mentioned"], "min_count": 2}',
 'healthcare_behavioral_specificity', 'Healthcare behavioral needs clinical specifics',
 'Healthcare behavioral responses must reference specific clinical scenarios with outcomes', 'error', 10),

('healthcare', NULL, NULL, 'situational', 'required_signal',
 '{"signals": ["protocol_awareness", "escalation_path", "team_involvement"], "min_count": 2}',
 'healthcare_situational_protocol', 'Healthcare situational must show process awareness',
 'Healthcare situational responses should demonstrate knowledge of protocols and escalation paths', 'error', 10),

('healthcare', NULL, NULL, NULL, 'red_flag_mandatory',
 '{"flags": ["patient_safety_violation", "hipaa_violation", "scope_of_practice_violation", "negligence_indicator"]}',
 'healthcare_critical_redflags', 'Healthcare must flag critical violations',
 'Healthcare evaluations MUST check for patient safety, HIPAA, and scope of practice violations', 'error', 5),

-- Medical Assistant evaluation
('healthcare', 'medical_assistant', NULL, 'situational', 'required_signal',
 '{"signals": ["vitals_interpretation", "provider_communication", "documentation_mention"], "min_count": 2}',
 'ma_situational_specifics', 'MA situational needs role-specific elements',
 'MA situational responses should demonstrate vitals knowledge and provider communication', 'warning', 15),

-- RN evaluation
('healthcare', 'registered_nurse', NULL, 'technical', 'required_dimension',
 '{"dimension": "clinical_accuracy", "weight": 1.5}',
 'rn_clinical_accuracy_critical', 'RN clinical accuracy heavily weighted',
 'RN technical questions must heavily weight clinical/medical accuracy', 'error', 5),

('healthcare', 'registered_nurse', NULL, 'situational', 'required_signal',
 '{"signals": ["nursing_process", "assessment_action", "patient_advocacy"], "min_count": 2}',
 'rn_nursing_process', 'RN responses should follow nursing process',
 'RN situational responses should demonstrate nursing process (assess, diagnose, plan, implement, evaluate)', 'error', 10)

ON CONFLICT (sector_slug, role_slug, level_slug, question_category, rule_type, rule_name) DO UPDATE SET
    rule_config = EXCLUDED.rule_config,
    violation_message = EXCLUDED.violation_message;

-- ============================================================================
-- HEALTHCARE SCORING SIGNALS
-- ============================================================================
INSERT INTO sector_scoring_signals (sector_slug, role_slug, signal_type, dimension_slug, signal_text, signal_weight, applies_to_categories, example_good, example_poor) VALUES

-- Medical Assistant signals
('healthcare', 'medical_assistant', 'positive', 'technical_competency', 'Correctly describes vital signs procedure', 1.2, ARRAY['technical', 'situational'],
 'First I would take their blood pressure using the cuff on the right arm at heart level, then pulse, respirations, and temperature', 'I take their vitals'),
('healthcare', 'medical_assistant', 'positive', 'clinical_judgment', 'Recognizes abnormal findings requiring escalation', 1.3, ARRAY['situational'],
 'With a BP of 180/110 and patient reporting headache, I would immediately notify the provider before continuing with rooming', 'I would write it down and tell the doctor later'),
('healthcare', 'medical_assistant', 'positive', 'communication', 'Explains procedures clearly to patient', 1.1, ARRAY['behavioral', 'situational'],
 'I explain what I am about to do, why we need to do it, and what they should expect to feel', 'I just do what needs to be done'),
('healthcare', 'medical_assistant', 'negative', 'patient_safety', 'Dismisses patient concerns', 1.5, ARRAY['behavioral', 'situational'],
 NULL, 'Told the patient they were probably fine and not to worry'),
('healthcare', 'medical_assistant', 'required', 'depth_for_level', 'Describes specific clinical tasks accurately', 1.3, ARRAY['technical', 'situational'],
 'Demonstrates knowledge of rooming workflow: greeting, vitals, chief complaint, allergy verification, medication reconciliation', 'Vague about actual clinical workflow'),

-- Registered Nurse signals
('healthcare', 'registered_nurse', 'positive', 'clinical_judgment', 'Applies nursing process systematically', 1.3, ARRAY['situational'],
 'First I would assess the patient, check their vitals and do a focused assessment, then determine the priority intervention', 'I would call the doctor immediately'),
('healthcare', 'registered_nurse', 'positive', 'technical_competency', 'Demonstrates medication safety awareness', 1.4, ARRAY['technical'],
 'I verify patient, medication, dose, route, and time before administration, and check for allergies and interactions', 'I give the medication as ordered'),
('healthcare', 'registered_nurse', 'positive', 'communication', 'Uses SBAR for provider communication', 1.2, ARRAY['situational'],
 'I would call the physician using SBAR: Situation is acute change in mental status, Background is 82yo with CHF...', 'I would tell the doctor the patient doesn''t look good'),
('healthcare', 'registered_nurse', 'negative', 'patient_safety', 'Skips safety checks for efficiency', 1.8, ARRAY['situational', 'behavioral'],
 NULL, 'Sometimes skip the two-patient-identifier check when we are busy'),
('healthcare', 'registered_nurse', 'required', 'critical_thinking', 'Shows prioritization in complex scenarios', 1.4, ARRAY['situational'],
 'With three patients needing attention, I would prioritize based on ABC - the patient with breathing difficulty first', 'Would try to see everyone at the same time'),

-- General healthcare signals
('healthcare', NULL, 'positive', 'integrity', 'Acknowledges limitations and seeks help', 1.2, ARRAY['behavioral', 'situational'],
 'If I am unsure, I always ask a more experienced colleague or look up the protocol rather than guess', 'I figure it out on my own'),
('healthcare', NULL, 'negative', 'integrity', 'Indicates willingness to cut corners', 2.0, ARRAY['behavioral', 'situational'],
 NULL, 'When it is really busy, some steps can be skipped'),
('healthcare', NULL, 'positive', 'patient_focus', 'Centers response on patient experience', 1.2, ARRAY['behavioral'],
 'Most importantly, I made sure the patient felt heard and understood what was happening with their care', 'I completed all my tasks correctly')

ON CONFLICT DO NOTHING;

-- ============================================================================
-- HEALTHCARE ROLE COMPETENCY REQUIREMENTS
-- ============================================================================
INSERT INTO role_competency_requirements (role_slug, level_slug, sector_slug, competency_slug, is_required, minimum_score, weight, expected_depth, must_have_elements) VALUES

-- Medical Assistant requirements
('medical_assistant', 'junior', 'healthcare', 'clinical_skills', true, 3.0, 1.2, 'Can perform basic clinical tasks with supervision', ARRAY['vitals technique', 'rooming workflow', 'basic patient interaction']),
('medical_assistant', 'junior', 'healthcare', 'communication', true, 3.0, 1.0, 'Clear patient communication and provider reporting', ARRAY['patient greeting', 'explains procedures', 'reports to provider']),
('medical_assistant', 'mid', 'healthcare', 'clinical_judgment', true, 3.5, 1.3, 'Recognizes abnormal findings and knows when to escalate', ARRAY['identifies abnormal vitals', 'appropriate escalation', 'prioritizes tasks']),
('medical_assistant', 'mid', 'healthcare', 'documentation', true, 3.5, 1.1, 'Accurate and complete EMR documentation', ARRAY['chart accuracy', 'complete information', 'timely documentation']),
('medical_assistant', 'senior', 'healthcare', 'leadership', true, 3.0, 1.0, 'Can train new MAs and optimize clinic flow', ARRAY['mentoring', 'workflow optimization', 'team coordination']),

-- Registered Nurse requirements
('registered_nurse', 'junior', 'healthcare', 'patient_assessment', true, 3.0, 1.3, 'Can perform systematic patient assessments', ARRAY['head-to-toe assessment', 'vital signs interpretation', 'basic documentation']),
('registered_nurse', 'junior', 'healthcare', 'medication_safety', true, 3.5, 1.4, 'Follows all medication safety protocols', ARRAY['five rights', 'allergy check', 'double verification for high-risk meds']),
('registered_nurse', 'mid', 'healthcare', 'clinical_judgment', true, 3.5, 1.4, 'Makes sound clinical decisions with moderate independence', ARRAY['prioritizes care', 'recognizes deterioration', 'initiates interventions']),
('registered_nurse', 'mid', 'healthcare', 'care_coordination', true, 3.5, 1.2, 'Coordinates care across disciplines', ARRAY['interdisciplinary communication', 'discharge planning', 'patient/family education']),
('registered_nurse', 'senior', 'healthcare', 'critical_care', true, 4.0, 1.5, 'Manages complex or critical patients', ARRAY['handles emergencies', 'complex medication management', 'leads code response']),
('registered_nurse', 'senior', 'healthcare', 'leadership', true, 3.5, 1.2, 'Charge nurse and preceptor capabilities', ARRAY['staff delegation', 'precepting new nurses', 'conflict resolution'])

ON CONFLICT (role_slug, level_slug, sector_slug, competency_slug) DO UPDATE SET
    is_required = EXCLUDED.is_required,
    minimum_score = EXCLUDED.minimum_score,
    weight = EXCLUDED.weight,
    expected_depth = EXCLUDED.expected_depth,
    must_have_elements = EXCLUDED.must_have_elements;
