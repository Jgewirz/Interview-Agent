"use strict";
/**
 * Validation and Guardrails
 * Ensures interview sessions are valid and no hallucination occurs
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.validateNoHallucination = validateNoHallucination;
exports.validateInput = validateInput;
exports.validateSessionStructure = validateSessionStructure;
exports.validateRubricsPresent = validateRubricsPresent;
exports.validateSession = validateSession;
const neon_1 = require("../db/neon");
/**
 * Validate that all questions in session exist in database
 * This is the core "no hallucination" check
 */
async function validateNoHallucination(session) {
    const invalidQuestions = [];
    // Get all question IDs from session
    const questionIds = session.session.map((q) => q.question_id);
    if (questionIds.length === 0) {
        return { valid: true, invalidQuestions: [] };
    }
    // Check all IDs exist in database
    const dbResults = await (0, neon_1.sql) `
    SELECT id, question_text FROM questions
    WHERE id = ANY(${questionIds}::uuid[])
  `;
    const dbQuestionMap = new Map(dbResults.map((r) => [r.id, r.question_text]));
    for (const sessionQ of session.session) {
        const dbText = dbQuestionMap.get(sessionQ.question_id);
        if (!dbText) {
            invalidQuestions.push({
                id: sessionQ.question_id,
                reason: 'Question ID does not exist in database',
            });
        }
        else if (dbText !== sessionQ.question_text) {
            // Check for text mismatch (potential tampering)
            invalidQuestions.push({
                id: sessionQ.question_id,
                reason: 'Question text does not match database',
            });
        }
    }
    return {
        valid: invalidQuestions.length === 0,
        invalidQuestions,
    };
}
/**
 * Validate user input
 */
function validateInput(input) {
    const errors = [];
    // Required fields
    if (!input.role_slug || typeof input.role_slug !== 'string') {
        errors.push('role_slug is required and must be a string');
    }
    if (!input.level_slug || typeof input.level_slug !== 'string') {
        errors.push('level_slug is required and must be a string');
    }
    // Optional fields validation
    if (input.question_count !== undefined) {
        if (!Number.isInteger(input.question_count) || input.question_count < 1 || input.question_count > 50) {
            errors.push('question_count must be an integer between 1 and 50');
        }
    }
    if (input.interview_length_minutes !== undefined) {
        if (!Number.isInteger(input.interview_length_minutes) ||
            input.interview_length_minutes < 5 ||
            input.interview_length_minutes > 120) {
            errors.push('interview_length_minutes must be an integer between 5 and 120');
        }
    }
    if (input.focus_tags !== undefined) {
        if (!Array.isArray(input.focus_tags)) {
            errors.push('focus_tags must be an array of strings');
        }
        else if (input.focus_tags.some((t) => typeof t !== 'string')) {
            errors.push('All focus_tags must be strings');
        }
    }
    if (input.company_style !== undefined) {
        const validStyles = ['faang', 'startup', 'enterprise', 'consulting'];
        if (!validStyles.includes(input.company_style)) {
            errors.push(`company_style must be one of: ${validStyles.join(', ')}`);
        }
    }
    return {
        valid: errors.length === 0,
        errors,
    };
}
/**
 * Validate session structure
 */
function validateSessionStructure(session) {
    const warnings = [];
    // Check for required sections
    const sections = session.session.map((q) => q.section);
    const uniqueSections = new Set(sections);
    if (!uniqueSections.has('warmup')) {
        warnings.push('Session is missing warmup section - may feel abrupt');
    }
    if (!uniqueSections.has('wrapup')) {
        warnings.push('Session is missing wrapup section - candidate may not get closure');
    }
    // Check ordering
    const sectionOrder = ['warmup', 'core', 'depth', 'wrapup'];
    let lastSectionIndex = -1;
    for (const q of session.session) {
        const currentIndex = sectionOrder.indexOf(q.section);
        if (currentIndex < lastSectionIndex) {
            warnings.push(`Question #${q.order} is in ${q.section} section but comes after a later section`);
        }
        lastSectionIndex = Math.max(lastSectionIndex, currentIndex);
    }
    // Check difficulty progression
    let lastDifficulty = 0;
    let difficultyDrops = 0;
    for (const q of session.session) {
        // We don't have difficulty directly on SessionQuestion, so skip this check
        // In a real implementation, we'd track this
    }
    // Check coverage balance
    const coverage = session.meta.coverage;
    const totalQuestions = Object.values(coverage).reduce((a, b) => a + b, 0);
    if (totalQuestions === 0) {
        warnings.push('Session has no questions');
    }
    else {
        // Check if any category is over-represented (>70%)
        for (const [category, count] of Object.entries(coverage)) {
            const percentage = (count / totalQuestions) * 100;
            if (percentage > 70) {
                warnings.push(`${category} questions make up ${percentage.toFixed(0)}% of the interview - may be unbalanced`);
            }
        }
    }
    // Check timebox totals
    const totalTime = session.session.reduce((sum, q) => sum + q.timebox_minutes, 0);
    if (totalTime > session.meta.interview_length_minutes * 1.2) {
        warnings.push(`Total question time (${totalTime} min) exceeds interview length (${session.meta.interview_length_minutes} min) by >20%`);
    }
    return {
        valid: true, // Warnings don't make it invalid
        warnings,
    };
}
/**
 * Validate rubrics are present
 */
function validateRubricsPresent(session) {
    const questionsWithoutRubrics = [];
    for (const q of session.session) {
        if ((!q.rubric_good_signals || q.rubric_good_signals.length === 0) &&
            (!q.rubric_red_flags || q.rubric_red_flags.length === 0)) {
            questionsWithoutRubrics.push(q.question_id);
        }
    }
    return {
        complete: questionsWithoutRubrics.length === 0,
        questionsWithoutRubrics,
    };
}
/**
 * Full validation suite
 */
async function validateSession(session) {
    const [hallucinationCheck, structureCheck, rubricsCheck] = await Promise.all([
        validateNoHallucination(session),
        Promise.resolve(validateSessionStructure(session)),
        Promise.resolve(validateRubricsPresent(session)),
    ]);
    const valid = hallucinationCheck.valid &&
        structureCheck.warnings.length < 3 &&
        session.session.length > 0;
    let summary = '';
    if (hallucinationCheck.valid && structureCheck.warnings.length === 0) {
        summary = 'Session is valid and well-structured';
    }
    else if (!hallucinationCheck.valid) {
        summary = `CRITICAL: ${hallucinationCheck.invalidQuestions.length} questions not found in database`;
    }
    else {
        summary = `Session valid with ${structureCheck.warnings.length} warnings`;
    }
    return {
        valid,
        noHallucination: hallucinationCheck.valid,
        structureWarnings: structureCheck.warnings,
        rubricsComplete: rubricsCheck.complete,
        summary,
    };
}
//# sourceMappingURL=validate.js.map