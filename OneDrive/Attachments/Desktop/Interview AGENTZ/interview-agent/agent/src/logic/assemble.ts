/**
 * Interview Session Assembly
 * Core logic for building realistic interview sessions
 */

import {
  UserInput,
  InterviewSession,
  SessionQuestion,
  CoverageMap,
  AssembleResult,
  InsufficientCoverageError,
  InterviewSection,
  DBQuestion,
  DBLevel,
  DBRole,
  RoleTemplateConfig,
} from '../types';
import {
  getQuestionsByCategory,
  getQuestionsByDifficulty,
  getFollowups,
  getRoleBySlug,
  getLevelBySlug,
  getRoleTemplates,
} from '../retrieval/search';
import {
  getRoleTemplate,
  getLevelAdjustment,
  calculateCategoryCounts,
  getExpectedDepth,
  matchesCompanyStyle,
} from './templates';

/**
 * Main function: Assemble a complete interview session
 */
export async function assembleInterviewSession(
  input: UserInput
): Promise<AssembleResult> {
  // Set defaults
  const {
    role_slug,
    level_slug,
    company_style,
    focus_tags = [],
    interview_length_minutes = 30,
    question_count = 10,
  } = input;

  // 1. Validate role and level exist
  const role = await getRoleBySlug(role_slug);
  const level = await getLevelBySlug(level_slug);

  if (!role) {
    return {
      status: 'insufficient_db_coverage',
      missing_areas: [`Role not found: ${role_slug}`],
      suggested_relaxations: ['Check available roles with getAllRoles()'],
    };
  }

  if (!level) {
    return {
      status: 'insufficient_db_coverage',
      missing_areas: [`Level not found: ${level_slug}`],
      suggested_relaxations: ['Check available levels with getAllLevels()'],
    };
  }

  // 2. Get template from DB or fall back to default
  const dbTemplates = await getRoleTemplates(role_slug, level_slug);
  let template = getRoleTemplate(role_slug);

  if (dbTemplates.length > 0) {
    // Use DB template if available
    const dbTemplate: RoleTemplateConfig = {
      behavioral: 0,
      technical: 0,
      situational: 0,
      general: 0,
    };
    for (const t of dbTemplates) {
      const category = t.category_slug;
      if (category === 'behavioral') dbTemplate.behavioral = t.percentage;
      else if (category === 'technical') dbTemplate.technical = t.percentage;
      else if (category === 'situational') dbTemplate.situational = t.percentage;
      else if (category === 'general') dbTemplate.general = t.percentage;
    }
    template = dbTemplate;
  }

  // 3. Calculate how many questions per category
  const categoryCounts = calculateCategoryCounts(template, question_count, level_slug);
  const levelAdj = getLevelAdjustment(level_slug);

  // 4. Retrieve questions for each category
  const collectedQuestions: DBQuestion[] = [];
  const usedIds: string[] = [];
  const missingAreas: string[] = [];

  for (const [category, count] of Object.entries(categoryCounts)) {
    if (count === 0) continue;

    const questions = await getQuestionsByCategory(
      role_slug,
      level_slug,
      category,
      count,
      usedIds
    );

    // Filter by focus tags if specified
    let filtered = questions;
    if (focus_tags.length > 0) {
      filtered = questions.filter((q) =>
        q.tags.some((t) =>
          focus_tags.some((f) => t.toLowerCase().includes(f.toLowerCase()))
        )
      );
      // If too few match tags, use original set
      if (filtered.length < Math.ceil(count / 2)) {
        filtered = questions;
      }
    }

    // Filter by company style if specified
    if (company_style) {
      const styleFiltered = filtered.filter((q) =>
        matchesCompanyStyle(q.tags, company_style)
      );
      if (styleFiltered.length >= Math.ceil(count / 2)) {
        filtered = styleFiltered;
      }
    }

    if (filtered.length < count) {
      missingAreas.push(
        `${category}: found ${filtered.length}/${count} questions`
      );
    }

    collectedQuestions.push(...filtered.slice(0, count));
    usedIds.push(...filtered.slice(0, count).map((q) => q.id));
  }

  // 5. Check if we have enough questions
  if (collectedQuestions.length < Math.ceil(question_count * 0.7)) {
    return {
      status: 'insufficient_db_coverage',
      missing_areas: missingAreas,
      suggested_relaxations: [
        'Remove focus_tags filter',
        'Widen difficulty range',
        'Use a more general role',
        'Reduce question_count',
      ],
      partial_session: buildSessionQuestions(
        collectedQuestions,
        level,
        await getFollowups(collectedQuestions.map((q) => q.id))
      ),
    };
  }

  // 6. Get follow-ups for all questions
  const followupMap = await getFollowups(collectedQuestions.map((q) => q.id));

  // 7. Sequence questions realistically
  const sessionQuestions = sequenceQuestions(
    collectedQuestions,
    level,
    followupMap,
    question_count
  );

  // 8. Calculate actual coverage
  const actualCoverage = calculateActualCoverage(sessionQuestions);

  // 9. Build final session
  const session: InterviewSession = {
    meta: {
      role_slug,
      level_slug,
      role_name: role.name,
      level_name: level.name,
      interview_length_minutes,
      question_count: sessionQuestions.length,
      template_used: dbTemplates.length > 0 ? 'database' : 'default',
      coverage: actualCoverage,
      focus_tags: focus_tags.length > 0 ? focus_tags : undefined,
      company_style,
    },
    session: sessionQuestions,
    notes_for_interviewer: buildInterviewerNotes(
      sessionQuestions,
      level_slug,
      company_style
    ),
  };

  return session;
}

/**
 * Sequence questions in realistic interview order
 */
function sequenceQuestions(
  questions: DBQuestion[],
  level: DBLevel,
  followupMap: Map<string, { followup_text: string }[]>,
  targetCount: number
): SessionQuestion[] {
  const result: SessionQuestion[] = [];

  // Sort questions by difficulty
  const sorted = [...questions].sort((a, b) => a.difficulty - b.difficulty);

  // Categorize by type
  const behavioral = sorted.filter((q) => q.question_type === 'behavioral');
  const technical = sorted.filter((q) => q.question_type === 'technical');
  const situational = sorted.filter((q) => q.question_type === 'situational');
  const general = sorted.filter((q) => q.question_type === 'general');

  // Build interview structure
  // 1. Warm-up: 1-2 easy questions (general/easy behavioral)
  const warmupCount = Math.min(2, Math.ceil(targetCount * 0.15));
  const warmupQuestions = [
    ...general.splice(0, 1),
    ...behavioral.filter((q) => q.difficulty <= 2).splice(0, warmupCount - 1),
  ];

  for (const q of warmupQuestions.slice(0, warmupCount)) {
    result.push(buildSessionQuestion(q, 'warmup', level, followupMap, result.length + 1));
  }

  // 2. Core: Main evaluation questions (alternating categories)
  const coreCount = Math.ceil(targetCount * 0.6);
  const coreQuestions: DBQuestion[] = [];

  // Alternate between technical, behavioral, and situational
  const pools = [technical, situational, behavioral];
  let poolIndex = 0;

  while (coreQuestions.length < coreCount) {
    const pool = pools[poolIndex % pools.length];
    if (pool.length > 0) {
      coreQuestions.push(pool.shift()!);
    }
    poolIndex++;

    // Safety: if all pools empty, break
    if (pools.every((p) => p.length === 0)) break;
  }

  for (const q of coreQuestions) {
    result.push(buildSessionQuestion(q, 'core', level, followupMap, result.length + 1));
  }

  // 3. Depth: Harder questions with follow-ups
  const depthCount = Math.ceil(targetCount * 0.2);
  const depthQuestions = [
    ...situational.filter((q) => q.difficulty >= 4).splice(0, depthCount),
    ...technical.filter((q) => q.difficulty >= 4).splice(0, depthCount - situational.length),
  ].slice(0, depthCount);

  for (const q of depthQuestions) {
    result.push(buildSessionQuestion(q, 'depth', level, followupMap, result.length + 1));
  }

  // 4. Wrap-up: Reflection question
  const wrapupCount = Math.max(1, targetCount - result.length);
  const wrapupQuestions = [
    ...general,
    ...behavioral.filter((q) => q.tags.includes('reflection') || q.tags.includes('growth')),
  ].slice(0, wrapupCount);

  for (const q of wrapupQuestions) {
    result.push(buildSessionQuestion(q, 'wrapup', level, followupMap, result.length + 1));
  }

  return result.slice(0, targetCount);
}

/**
 * Build a single session question
 */
function buildSessionQuestion(
  question: DBQuestion,
  section: InterviewSection,
  level: DBLevel,
  followupMap: Map<string, { followup_text: string }[]>,
  order: number
): SessionQuestion {
  const followups = followupMap.get(question.id) || [];
  const dbFollowups = followups.map((f) => f.followup_text);

  // Combine DB followups with question's JSONB followups
  const allFollowups = [
    ...dbFollowups,
    ...question.follow_up_questions.filter((f) => !dbFollowups.includes(f)),
  ].slice(0, 3);

  // Get expected depth for this level
  const expectedDepth =
    question.expected_depth_by_level[level.slug] ||
    getExpectedDepth(level.slug);

  // Extract competencies from tags
  const competencies = question.tags.filter((t) =>
    [
      'leadership',
      'communication',
      'teamwork',
      'problem-solving',
      'ownership',
      'adaptability',
      'customer-focus',
      'initiative',
    ].some((c) => t.toLowerCase().includes(c))
  );

  if (question.competency && !competencies.includes(question.competency)) {
    competencies.push(question.competency);
  }

  return {
    order,
    section,
    question_id: question.id,
    category: question.question_type,
    question_text: question.question_text,
    context: question.context,
    competency: competencies.length > 0 ? competencies : ['general'],
    expected_depth_by_level: expectedDepth,
    rubric_good_signals: question.rubric_good_signals,
    rubric_red_flags: question.rubric_red_flags,
    followups: allFollowups,
    timebox_minutes: Math.ceil(question.estimated_time_seconds / 60),
  };
}

/**
 * Build session questions from raw questions (for partial results)
 */
function buildSessionQuestions(
  questions: DBQuestion[],
  level: DBLevel,
  followupMap: Map<string, { followup_text: string }[]>
): SessionQuestion[] {
  return questions.map((q, i) =>
    buildSessionQuestion(q, 'core', level, followupMap, i + 1)
  );
}

/**
 * Calculate actual category coverage
 */
function calculateActualCoverage(questions: SessionQuestion[]): CoverageMap {
  const coverage: CoverageMap = {
    behavioral: 0,
    technical: 0,
    situational: 0,
    general: 0,
  };

  for (const q of questions) {
    const category = q.category as keyof CoverageMap;
    if (category in coverage) {
      coverage[category]++;
    }
  }

  return coverage;
}

/**
 * Build interviewer notes
 */
function buildInterviewerNotes(
  questions: SessionQuestion[],
  level_slug: string,
  company_style?: string
): string[] {
  const notes: string[] = [];

  // Level-specific notes
  const levelNotes: Record<string, string> = {
    junior:
      'Focus on fundamentals and learning potential. Look for enthusiasm and coachability.',
    mid: 'Evaluate project ownership and independent problem-solving. Expect concrete examples.',
    senior:
      'Probe for system-level thinking and leadership. Ask about mentoring and cross-team collaboration.',
    staff:
      'Focus on organizational impact and technical vision. Expect strategic thinking.',
    manager:
      'Evaluate people leadership and team building. Look for conflict resolution skills.',
  };

  if (levelNotes[level_slug]) {
    notes.push(levelNotes[level_slug]);
  }

  // Company style notes
  if (company_style) {
    const styleNotes: Record<string, string> = {
      faang:
        'Apply FAANG-style rigor. Expect clear STAR format and quantified results.',
      startup:
        'Evaluate for scrappiness and adaptability. Look for ownership mentality.',
      enterprise:
        'Focus on process adherence and stakeholder management. Look for cross-functional experience.',
      consulting:
        'Evaluate structured problem-solving and client communication skills.',
    };

    if (styleNotes[company_style]) {
      notes.push(styleNotes[company_style]);
    }
  }

  // Depth probing notes
  const depthQuestions = questions.filter((q) => q.section === 'depth');
  if (depthQuestions.length > 0) {
    notes.push(
      `For depth questions (#${depthQuestions.map((q) => q.order).join(', ')}), use follow-ups if candidate gives shallow answers.`
    );
  }

  // General notes
  notes.push(
    'If candidate struggles with a question, note it but move on. Do not dwell.'
  );
  notes.push(
    'Take brief notes on specific examples given - these are useful for calibration.'
  );

  return notes;
}
