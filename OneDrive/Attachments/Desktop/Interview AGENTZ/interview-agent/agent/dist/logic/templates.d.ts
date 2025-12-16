/**
 * Role Templates and Level Adjustments
 * Default interview structure configurations for different roles and levels
 */
import { RoleTemplateConfig, LevelAdjustment, CoverageMap } from '../types';
/**
 * Default role templates - used when no DB template exists
 * Maps role_slug -> category percentages
 */
export declare const DEFAULT_ROLE_TEMPLATES: Record<string, RoleTemplateConfig>;
/**
 * Level adjustments - how difficulty and focus changes with level
 */
export declare const LEVEL_ADJUSTMENTS: Record<string, LevelAdjustment>;
/**
 * Company style adjustments
 */
export declare const COMPANY_STYLE_ADJUSTMENTS: Record<string, {
    focus: string[];
    notes: string;
}>;
/**
 * Get template for a role, with fallback to default
 */
export declare function getRoleTemplate(role_slug: string): RoleTemplateConfig;
/**
 * Get level adjustment configuration
 */
export declare function getLevelAdjustment(level_slug: string): LevelAdjustment;
/**
 * Calculate actual question counts per category based on template and total count
 */
export declare function calculateCategoryCounts(template: RoleTemplateConfig, totalQuestions: number, level_slug: string): CoverageMap;
/**
 * Get expected depth description for a level
 */
export declare function getExpectedDepth(level_slug: string): string;
/**
 * Check if a tag matches company style focus
 */
export declare function matchesCompanyStyle(tags: string[], company_style: string | undefined): boolean;
//# sourceMappingURL=templates.d.ts.map