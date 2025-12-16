/**
 * Interview Agent - CLI Entry Point
 * Generates realistic mock interview sessions from database
 *
 * Usage:
 *   npm run dev -- '{"role_slug":"software_eng","level_slug":"senior"}'
 *   npm run dev -- --role software_eng --level senior --count 12
 */
export { assembleInterviewSession } from './logic/assemble';
export { validateInput, validateSession, validateNoHallucination } from './logic/validate';
export { searchQuestions, getFollowups, getAllRoles, getAllLevels } from './retrieval/search';
export * from './types';
//# sourceMappingURL=index.d.ts.map