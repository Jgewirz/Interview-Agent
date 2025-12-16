"use strict";
/**
 * Question Search and Retrieval Layer
 * Implements search_questions and get_followups functions
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.searchQuestions = searchQuestions;
exports.getQuestionsByCategory = getQuestionsByCategory;
exports.getQuestionsByDifficulty = getQuestionsByDifficulty;
exports.getFollowups = getFollowups;
exports.getRoleBySlug = getRoleBySlug;
exports.getLevelBySlug = getLevelBySlug;
exports.getRoleTemplates = getRoleTemplates;
exports.getAllRoles = getAllRoles;
exports.getAllLevels = getAllLevels;
const neon_1 = require("../db/neon");
/**
 * Search for interview questions based on role, level, and optional filters
 */
async function searchQuestions(params) {
    const { role_slug, level_slug, category = null, tags_any = [], query_text = null, k = 10, difficulty_min = 1, difficulty_max = 5, } = params;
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
    const queryParams = [role.id, level.id, role_slug, difficulty_min, difficulty_max];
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
    const results = await (0, neon_1.sql)(queryText, queryParams);
    return results.map((row) => ({
        question: transformDBQuestion(row),
        score: Number(row.relevance_score) || 0,
        match_reason: buildMatchReasons(row, params),
    }));
}
/**
 * Get questions by category for interview assembly
 */
async function getQuestionsByCategory(role_slug, level_slug, category, count, excludeIds = []) {
    const role = await getRoleBySlug(role_slug);
    const level = await getLevelBySlug(level_slug);
    if (!role || !level) {
        return [];
    }
    // Get difficulty range for this level
    const diffMin = level.difficulty_min;
    const diffMax = level.difficulty_max;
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
      q.competency
    FROM questions q
    JOIN question_categories qc ON q.category_id = qc.id
    WHERE q.is_active = true
      AND qc.name = $1
      AND q.difficulty >= $2
      AND q.difficulty <= $3
      AND (q.job_role_id = $4 OR q.job_role_id IS NULL)
  `;
    const params = [category, diffMin, diffMax, role.id];
    if (excludeIds.length > 0) {
        queryText += ` AND q.id NOT IN (SELECT unnest($${params.length + 1}::uuid[]))`;
        params.push(excludeIds);
    }
    queryText += `
    ORDER BY
      CASE WHEN q.job_role_id = $4 THEN 0 ELSE 1 END,
      RANDOM()
    LIMIT $${params.length + 1}
  `;
    params.push(count);
    const results = await (0, neon_1.sql)(queryText, params);
    return results.map((row) => transformDBQuestion(row));
}
/**
 * Get all questions by difficulty range
 */
async function getQuestionsByDifficulty(role_slug, difficultyMin, difficultyMax, count, excludeIds = []) {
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
    const params = [difficultyMin, difficultyMax];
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
    const results = await (0, neon_1.sql)(queryText, params);
    return results.map((row) => transformDBQuestion(row));
}
/**
 * Get follow-up questions for a set of question IDs
 */
async function getFollowups(questionIds) {
    if (questionIds.length === 0) {
        return new Map();
    }
    const results = await (0, neon_1.sql) `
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
    const followupMap = new Map();
    for (const row of results) {
        const questionId = row.question_id;
        if (!followupMap.has(questionId)) {
            followupMap.set(questionId, []);
        }
        followupMap.get(questionId).push({
            id: row.id,
            question_id: row.question_id,
            followup_text: row.followup_text,
            trigger_condition: row.trigger_condition,
            display_order: row.display_order,
        });
    }
    return followupMap;
}
/**
 * Get role by slug
 */
async function getRoleBySlug(slug) {
    const results = await (0, neon_1.sql) `
    SELECT id, slug, name, description, industry, experience_level
    FROM job_roles
    WHERE slug = ${slug} AND is_active = true
  `;
    if (results.length === 0)
        return null;
    const row = results[0];
    return {
        id: row.id,
        slug: row.slug,
        name: row.name,
        description: row.description,
        industry: row.industry,
        experience_level: row.experience_level,
    };
}
/**
 * Get level by slug
 */
async function getLevelBySlug(slug) {
    const results = await (0, neon_1.sql) `
    SELECT id, slug, name, description, years_experience_min, years_experience_max, difficulty_min, difficulty_max
    FROM levels
    WHERE slug = ${slug}
  `;
    if (results.length === 0)
        return null;
    const row = results[0];
    return {
        id: row.id,
        slug: row.slug,
        name: row.name,
        description: row.description,
        years_experience_min: row.years_experience_min,
        years_experience_max: row.years_experience_max,
        difficulty_min: row.difficulty_min,
        difficulty_max: row.difficulty_max,
    };
}
/**
 * Get role templates for a role+level combination
 */
async function getRoleTemplates(role_slug, level_slug) {
    const results = await (0, neon_1.sql) `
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
    return results.map((row) => ({
        job_role_id: row.job_role_id,
        level_id: row.level_id,
        category_slug: row.category_slug,
        percentage: Number(row.percentage),
        notes: row.notes,
    }));
}
/**
 * Get all available roles
 */
async function getAllRoles() {
    const results = await (0, neon_1.sql) `
    SELECT id, slug, name, description, industry, experience_level
    FROM job_roles
    WHERE is_active = true
    ORDER BY name
  `;
    return results.map((row) => ({
        id: row.id,
        slug: row.slug,
        name: row.name,
        description: row.description,
        industry: row.industry,
        experience_level: row.experience_level,
    }));
}
/**
 * Get all available levels
 */
async function getAllLevels() {
    const results = await (0, neon_1.sql) `
    SELECT id, slug, name, description, years_experience_min, years_experience_max, difficulty_min, difficulty_max
    FROM levels
    ORDER BY display_order
  `;
    return results.map((row) => ({
        id: row.id,
        slug: row.slug,
        name: row.name,
        description: row.description,
        years_experience_min: row.years_experience_min,
        years_experience_max: row.years_experience_max,
        difficulty_min: row.difficulty_min,
        difficulty_max: row.difficulty_max,
    }));
}
// ============================================
// HELPER FUNCTIONS
// ============================================
function transformDBQuestion(row) {
    return {
        id: row.id,
        job_role_id: row.job_role_id,
        category_id: row.category_id,
        question_text: row.question_text,
        context: row.context,
        difficulty: row.difficulty,
        estimated_time_seconds: row.estimated_time_seconds,
        question_type: row.question_type,
        follow_up_questions: parseJsonArray(row.follow_up_questions),
        probe_questions: parseJsonArray(row.probe_questions),
        tags: row.tags || [],
        rubric_good_signals: parseJsonArray(row.rubric_good_signals),
        rubric_red_flags: parseJsonArray(row.rubric_red_flags),
        time_minutes: row.time_minutes || 2,
        source_name: row.source_name,
        source_url: row.source_url,
        expected_depth_by_level: parseJsonObject(row.expected_depth_by_level),
        industry: row.industry,
        company: row.company,
        competency: row.competency,
    };
}
function parseJsonArray(value) {
    if (Array.isArray(value))
        return value;
    if (typeof value === 'string') {
        try {
            const parsed = JSON.parse(value);
            return Array.isArray(parsed) ? parsed : [];
        }
        catch {
            return [];
        }
    }
    return [];
}
function parseJsonObject(value) {
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
        return value;
    }
    if (typeof value === 'string') {
        try {
            const parsed = JSON.parse(value);
            return typeof parsed === 'object' && parsed !== null ? parsed : {};
        }
        catch {
            return {};
        }
    }
    return {};
}
function buildMatchReasons(row, params) {
    const reasons = [];
    if (row.job_role_id) {
        reasons.push(`Matched role: ${params.role_slug}`);
    }
    else {
        reasons.push('General question (applicable to all roles)');
    }
    if (params.category && row.category_name === params.category) {
        reasons.push(`Category: ${params.category}`);
    }
    const tags = row.tags || [];
    const matchedTags = params.tags_any?.filter(t => tags.includes(t)) || [];
    if (matchedTags.length > 0) {
        reasons.push(`Tags: ${matchedTags.join(', ')}`);
    }
    return reasons;
}
//# sourceMappingURL=search.js.map