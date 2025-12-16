/**
 * Question Search and Retrieval Layer
 * Implements search_questions and get_followups functions
 */

import { sql } from '../db/neon';
import {
  SearchParams,
  SearchResult,
  DBQuestion,
  DBFollowup,
  DBRole,
  DBLevel,
  DBRoleTemplate,
} from '../types';

/**
 * Search for interview questions based on role, level, and optional filters
 */
export async function searchQuestions(params: SearchParams): Promise<SearchResult[]> {
  const {
    role_slug,
    level_slug,
    category = null,
    tags_any = [],
    query_text = null,
    k = 10,
    difficulty_min = 1,
    difficulty_max = 5,
  } = params;

  // First, get the role and level info
  const role = await getRoleBySlug(role_slug);
  const level = await getLevelBySlug(level_slug);

  if (!role) {
    throw new Error(`Unknown role: ${role_slug}`);
  }
  if (!level) {
    throw new Error(`Unknown level: ${level_slug}`);
  }

  // Build the query dynamically
  let queryText = `
    SELECT DISTINCT
      q.id,
      q.job_role_id,
      q.category_id,
      q.question_text,
      q.context,
      q.difficulty,
      q.estimated_time_seconds,
      q.question_type,
      q.follow_up_questions,
      q.probe_questions,
      q.tags,
      COALESCE(q.rubric_good_signals, '[]'::jsonb) as rubric_good_signals,
      COALESCE(q.rubric_red_flags, '[]'::jsonb) as rubric_red_flags,
      COALESCE(q.time_minutes, 2) as time_minutes,
      q.source_name,
      q.source_url,
      COALESCE(q.expected_depth_by_level, '{}'::jsonb) as expected_depth_by_level,
      q.industry,
      q.company,
      q.competency,
      qc.name as category_name,
      -- Calculate relevance score
      CASE
        WHEN q.job_role_id = $1 THEN 10
        WHEN q.job_role_id IS NULL THEN 5
        ELSE 0
      END +
      CASE
        WHEN q.difficulty BETWEEN $4 AND $5 THEN 5
        ELSE 0
      END as relevance_score
    FROM questions q
    JOIN question_categories qc ON q.category_id = qc.id
    WHERE q.is_active = true
      AND q.difficulty >= $4
      AND q.difficulty <= $5
      AND (q.job_role_id = $1 OR q.job_role_id IS NULL)
  `;

  const queryParams: unknown[] = [role.id, level.id, role_slug, difficulty_min, difficulty_max];

  // Add category filter
  if (category) {
    queryText += ` AND qc.name = $${queryParams.length + 1}`;
    queryParams.push(category);
  }

  // Add tags filter
  if (tags_any.length > 0) {
    queryText += ` AND q.tags && $${queryParams.length + 1}::text[]`;
    queryParams.push(tags_any);
  }

  // Add text search
  if (query_text) {
    queryText += ` AND to_tsvector('english', q.question_text) @@ plainto_tsquery('english', $${queryParams.length + 1})`;
    queryParams.push(query_text);
  }

  // Order by relevance and difficulty
  queryText += `
    ORDER BY relevance_score DESC, q.difficulty ASC
    LIMIT $${queryParams.length + 1}
  `;
  queryParams.push(k);

  const results = await sql(queryText, queryParams);

  return results.map((row: Record<string, unknown>) => ({
    question: transformDBQuestion(row),
    score: Number(row.relevance_score) || 0,
    match_reason: buildMatchReasons(row, params),
  }));
}

/**
 * Get questions by category for interview assembly
 */
export async function getQuestionsByCategory(
  role_slug: string,
  level_slug: string,
  category: string,
  count: number,
  excludeIds: string[] = []
): Promise<DBQuestion[]> {
  const role = await getRoleBySlug(role_slug);
  const level = await getLevelBySlug(level_slug);

  if (!role || !level) {
    return [];
  }

  // Get difficulty range for this level
  const diffMin = level.difficulty_min;
  const diffMax = level.difficulty_max;

  let queryText = `
    SELECT
      q.id,
      q.job_role_id,
      q.category_id,
      q.question_text,
      q.context,
      q.difficulty,
      q.estimated_time_seconds,
      q.question_type,
      q.follow_up_questions,
      q.probe_questions,
      q.tags,
      COALESCE(q.rubric_good_signals, '[]'::jsonb) as rubric_good_signals,
      COALESCE(q.rubric_red_flags, '[]'::jsonb) as rubric_red_flags,
      COALESCE(q.time_minutes, 2) as time_minutes,
      q.source_name,
      q.source_url,
      COALESCE(q.expected_depth_by_level, '{}'::jsonb) as expected_depth_by_level,
      q.industry,
      q.company,
      q.competency,
      CASE WHEN q.job_role_id = $4 THEN 0 ELSE 1 END as role_priority,
      RANDOM() as rand_order
    FROM questions q
    JOIN question_categories qc ON q.category_id = qc.id
    WHERE q.is_active = true
      AND qc.name = $1
      AND q.difficulty >= $2
      AND q.difficulty <= $3
      AND (q.job_role_id = $4 OR q.job_role_id IS NULL)
  `;

  const params: unknown[] = [category, diffMin, diffMax, role.id];

  if (excludeIds.length > 0) {
    queryText += ` AND q.id NOT IN (SELECT unnest($${params.length + 1}::uuid[]))`;
    params.push(excludeIds);
  }

  queryText += `
    ORDER BY role_priority, rand_order
    LIMIT $${params.length + 1}
  `;
  params.push(count);

  const results = await sql(queryText, params);
  return results.map((row: Record<string, unknown>) => transformDBQuestion(row));
}

/**
 * Get all questions by difficulty range
 */
export async function getQuestionsByDifficulty(
  role_slug: string,
  difficultyMin: number,
  difficultyMax: number,
  count: number,
  excludeIds: string[] = []
): Promise<DBQuestion[]> {
  const role = await getRoleBySlug(role_slug);

  let queryText = `
    SELECT
      q.id,
      q.job_role_id,
      q.category_id,
      q.question_text,
      q.context,
      q.difficulty,
      q.estimated_time_seconds,
      q.question_type,
      q.follow_up_questions,
      q.probe_questions,
      q.tags,
      COALESCE(q.rubric_good_signals, '[]'::jsonb) as rubric_good_signals,
      COALESCE(q.rubric_red_flags, '[]'::jsonb) as rubric_red_flags,
      COALESCE(q.time_minutes, 2) as time_minutes,
      q.source_name,
      q.source_url,
      COALESCE(q.expected_depth_by_level, '{}'::jsonb) as expected_depth_by_level,
      q.industry,
      q.company,
      q.competency
    FROM questions q
    WHERE q.is_active = true
      AND q.difficulty >= $1
      AND q.difficulty <= $2
  `;

  const params: unknown[] = [difficultyMin, difficultyMax];

  if (role) {
    queryText += ` AND (q.job_role_id = $${params.length + 1} OR q.job_role_id IS NULL)`;
    params.push(role.id);
  }

  if (excludeIds.length > 0) {
    queryText += ` AND q.id NOT IN (SELECT unnest($${params.length + 1}::uuid[]))`;
    params.push(excludeIds);
  }

  queryText += `
    ORDER BY RANDOM()
    LIMIT $${params.length + 1}
  `;
  params.push(count);

  const results = await sql(queryText, params);
  return results.map((row: Record<string, unknown>) => transformDBQuestion(row));
}

/**
 * Get follow-up questions for a set of question IDs
 */
export async function getFollowups(questionIds: string[]): Promise<Map<string, DBFollowup[]>> {
  if (questionIds.length === 0) {
    return new Map();
  }

  const results = await sql`
    SELECT
      id,
      question_id,
      followup_text,
      trigger_condition,
      display_order
    FROM followups
    WHERE question_id = ANY(${questionIds}::uuid[])
    ORDER BY question_id, display_order
  `;

  const followupMap = new Map<string, DBFollowup[]>();

  for (const row of results) {
    const questionId = row.question_id as string;
    if (!followupMap.has(questionId)) {
      followupMap.set(questionId, []);
    }
    followupMap.get(questionId)!.push({
      id: row.id as string,
      question_id: row.question_id as string,
      followup_text: row.followup_text as string,
      trigger_condition: row.trigger_condition as string | null,
      display_order: row.display_order as number,
    });
  }

  return followupMap;
}

/**
 * Get role by slug
 */
export async function getRoleBySlug(slug: string): Promise<DBRole | null> {
  const results = await sql`
    SELECT id, slug, name, description, industry, experience_level
    FROM job_roles
    WHERE slug = ${slug} AND is_active = true
  `;

  if (results.length === 0) return null;

  const row = results[0];
  return {
    id: row.id as string,
    slug: row.slug as string,
    name: row.name as string,
    description: row.description as string,
    industry: row.industry as string,
    experience_level: row.experience_level as string,
  };
}

/**
 * Get level by slug
 */
export async function getLevelBySlug(slug: string): Promise<DBLevel | null> {
  const results = await sql`
    SELECT id, slug, name, description, years_experience_min, years_experience_max, difficulty_min, difficulty_max
    FROM levels
    WHERE slug = ${slug}
  `;

  if (results.length === 0) return null;

  const row = results[0];
  return {
    id: row.id as string,
    slug: row.slug as string,
    name: row.name as string,
    description: row.description as string,
    years_experience_min: row.years_experience_min as number,
    years_experience_max: row.years_experience_max as number | null,
    difficulty_min: row.difficulty_min as number,
    difficulty_max: row.difficulty_max as number,
  };
}

/**
 * Get role templates for a role+level combination
 */
export async function getRoleTemplates(
  role_slug: string,
  level_slug: string
): Promise<DBRoleTemplate[]> {
  const results = await sql`
    SELECT
      rt.job_role_id,
      rt.level_id,
      rt.category_slug,
      rt.percentage,
      rt.notes
    FROM role_templates rt
    JOIN job_roles jr ON rt.job_role_id = jr.id
    JOIN levels l ON rt.level_id = l.id
    WHERE jr.slug = ${role_slug}
      AND l.slug = ${level_slug}
    ORDER BY rt.percentage DESC
  `;

  return results.map((row: Record<string, unknown>) => ({
    job_role_id: row.job_role_id as string,
    level_id: row.level_id as string,
    category_slug: row.category_slug as string,
    percentage: Number(row.percentage),
    notes: row.notes as string | null,
  }));
}

/**
 * Get all available roles
 */
export async function getAllRoles(): Promise<DBRole[]> {
  const results = await sql`
    SELECT id, slug, name, description, industry, experience_level
    FROM job_roles
    WHERE is_active = true
    ORDER BY name
  `;

  return results.map((row: Record<string, unknown>) => ({
    id: row.id as string,
    slug: row.slug as string,
    name: row.name as string,
    description: row.description as string,
    industry: row.industry as string,
    experience_level: row.experience_level as string,
  }));
}

/**
 * Get all available levels
 */
export async function getAllLevels(): Promise<DBLevel[]> {
  const results = await sql`
    SELECT id, slug, name, description, years_experience_min, years_experience_max, difficulty_min, difficulty_max
    FROM levels
    ORDER BY display_order
  `;

  return results.map((row: Record<string, unknown>) => ({
    id: row.id as string,
    slug: row.slug as string,
    name: row.name as string,
    description: row.description as string,
    years_experience_min: row.years_experience_min as number,
    years_experience_max: row.years_experience_max as number | null,
    difficulty_min: row.difficulty_min as number,
    difficulty_max: row.difficulty_max as number,
  }));
}

// ============================================
// HELPER FUNCTIONS
// ============================================

function transformDBQuestion(row: Record<string, unknown>): DBQuestion {
  return {
    id: row.id as string,
    job_role_id: row.job_role_id as string | null,
    category_id: row.category_id as string,
    question_text: row.question_text as string,
    context: row.context as string | null,
    difficulty: row.difficulty as number,
    estimated_time_seconds: row.estimated_time_seconds as number,
    question_type: row.question_type as 'behavioral' | 'technical' | 'situational' | 'general',
    follow_up_questions: parseJsonArray(row.follow_up_questions),
    probe_questions: parseJsonArray(row.probe_questions),
    tags: (row.tags as string[]) || [],
    rubric_good_signals: parseJsonArray(row.rubric_good_signals),
    rubric_red_flags: parseJsonArray(row.rubric_red_flags),
    time_minutes: (row.time_minutes as number) || 2,
    source_name: row.source_name as string | null,
    source_url: row.source_url as string | null,
    expected_depth_by_level: parseJsonObject(row.expected_depth_by_level),
    industry: row.industry as string | null,
    company: row.company as string | null,
    competency: row.competency as string | null,
  };
}

function parseJsonArray(value: unknown): string[] {
  if (Array.isArray(value)) return value;
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }
  return [];
}

function parseJsonObject(value: unknown): Record<string, string> {
  if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
    return value as Record<string, string>;
  }
  if (typeof value === 'string') {
    try {
      const parsed = JSON.parse(value);
      return typeof parsed === 'object' && parsed !== null ? parsed : {};
    } catch {
      return {};
    }
  }
  return {};
}

function buildMatchReasons(row: Record<string, unknown>, params: SearchParams): string[] {
  const reasons: string[] = [];

  if (row.job_role_id) {
    reasons.push(`Matched role: ${params.role_slug}`);
  } else {
    reasons.push('General question (applicable to all roles)');
  }

  if (params.category && row.category_name === params.category) {
    reasons.push(`Category: ${params.category}`);
  }

  const tags = (row.tags as string[]) || [];
  const matchedTags = params.tags_any?.filter(t => tags.includes(t)) || [];
  if (matchedTags.length > 0) {
    reasons.push(`Tags: ${matchedTags.join(', ')}`);
  }

  return reasons;
}
