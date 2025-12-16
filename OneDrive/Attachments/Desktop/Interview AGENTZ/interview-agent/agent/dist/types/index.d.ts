/**
 * Interview Agent Type Definitions
 */
export interface UserInput {
    role_slug: string;
    level_slug: string;
    company_style?: string;
    focus_tags?: string[];
    interview_length_minutes?: number;
    question_count?: number;
}
export interface DBQuestion {
    id: string;
    job_role_id: string | null;
    category_id: string;
    question_text: string;
    context: string | null;
    difficulty: number;
    estimated_time_seconds: number;
    question_type: 'behavioral' | 'technical' | 'situational' | 'general';
    follow_up_questions: string[];
    probe_questions: string[];
    tags: string[];
    rubric_good_signals: string[];
    rubric_red_flags: string[];
    time_minutes: number;
    source_name: string | null;
    source_url: string | null;
    expected_depth_by_level: Record<string, string>;
    industry: string | null;
    company: string | null;
    competency: string | null;
}
export interface DBRole {
    id: string;
    slug: string;
    name: string;
    description: string;
    industry: string;
    experience_level: string;
}
export interface DBLevel {
    id: string;
    slug: string;
    name: string;
    description: string;
    years_experience_min: number;
    years_experience_max: number | null;
    difficulty_min: number;
    difficulty_max: number;
}
export interface DBRoleTemplate {
    job_role_id: string;
    level_id: string;
    category_slug: string;
    percentage: number;
    notes: string | null;
}
export interface DBFollowup {
    id: string;
    question_id: string;
    followup_text: string;
    trigger_condition: string | null;
    display_order: number;
}
export interface SearchParams {
    role_slug: string;
    level_slug: string;
    category?: string | null;
    tags_any?: string[];
    query_text?: string | null;
    k?: number;
    difficulty_min?: number;
    difficulty_max?: number;
}
export interface SearchResult {
    question: DBQuestion;
    score: number;
    match_reason: string[];
}
export type InterviewSection = 'warmup' | 'core' | 'depth' | 'wrapup';
export interface SessionQuestion {
    order: number;
    section: InterviewSection;
    question_id: string;
    category: string;
    question_text: string;
    context?: string | null;
    competency: string[];
    expected_depth_by_level: string;
    rubric_good_signals: string[];
    rubric_red_flags: string[];
    followups: string[];
    timebox_minutes: number;
}
export interface CoverageMap {
    behavioral: number;
    technical: number;
    situational: number;
    general: number;
}
export interface SessionMeta {
    role_slug: string;
    level_slug: string;
    role_name: string;
    level_name: string;
    interview_length_minutes: number;
    question_count: number;
    template_used: string;
    coverage: CoverageMap;
    focus_tags?: string[];
    company_style?: string;
}
export interface InterviewSession {
    meta: SessionMeta;
    session: SessionQuestion[];
    notes_for_interviewer: string[];
}
export interface InsufficientCoverageError {
    status: 'insufficient_db_coverage';
    missing_areas: string[];
    suggested_relaxations: string[];
    partial_session?: SessionQuestion[];
}
export type AssembleResult = InterviewSession | InsufficientCoverageError;
export interface RoleTemplateConfig {
    behavioral: number;
    technical: number;
    situational: number;
    general: number;
    notes?: Record<string, string>;
}
export interface LevelAdjustment {
    difficulty_range: [number, number];
    preferred_question_types: string[];
    depth_expectations: string;
}
//# sourceMappingURL=index.d.ts.map