/**
 * Question Search and Retrieval Layer
 * Implements search_questions and get_followups functions
 */
import { SearchParams, SearchResult, DBQuestion, DBFollowup, DBRole, DBLevel, DBRoleTemplate } from '../types';
/**
 * Search for interview questions based on role, level, and optional filters
 */
export declare function searchQuestions(params: SearchParams): Promise<SearchResult[]>;
/**
 * Get questions by category for interview assembly
 */
export declare function getQuestionsByCategory(role_slug: string, level_slug: string, category: string, count: number, excludeIds?: string[]): Promise<DBQuestion[]>;
/**
 * Get all questions by difficulty range
 */
export declare function getQuestionsByDifficulty(role_slug: string, difficultyMin: number, difficultyMax: number, count: number, excludeIds?: string[]): Promise<DBQuestion[]>;
/**
 * Get follow-up questions for a set of question IDs
 */
export declare function getFollowups(questionIds: string[]): Promise<Map<string, DBFollowup[]>>;
/**
 * Get role by slug
 */
export declare function getRoleBySlug(slug: string): Promise<DBRole | null>;
/**
 * Get level by slug
 */
export declare function getLevelBySlug(slug: string): Promise<DBLevel | null>;
/**
 * Get role templates for a role+level combination
 */
export declare function getRoleTemplates(role_slug: string, level_slug: string): Promise<DBRoleTemplate[]>;
/**
 * Get all available roles
 */
export declare function getAllRoles(): Promise<DBRole[]>;
/**
 * Get all available levels
 */
export declare function getAllLevels(): Promise<DBLevel[]>;
//# sourceMappingURL=search.d.ts.map