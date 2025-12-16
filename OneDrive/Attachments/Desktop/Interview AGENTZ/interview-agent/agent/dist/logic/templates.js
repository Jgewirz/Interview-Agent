"use strict";
/**
 * Role Templates and Level Adjustments
 * Default interview structure configurations for different roles and levels
 */
Object.defineProperty(exports, "__esModule", { value: true });
exports.COMPANY_STYLE_ADJUSTMENTS = exports.LEVEL_ADJUSTMENTS = exports.DEFAULT_ROLE_TEMPLATES = void 0;
exports.getRoleTemplate = getRoleTemplate;
exports.getLevelAdjustment = getLevelAdjustment;
exports.calculateCategoryCounts = calculateCategoryCounts;
exports.getExpectedDepth = getExpectedDepth;
exports.matchesCompanyStyle = matchesCompanyStyle;
/**
 * Default role templates - used when no DB template exists
 * Maps role_slug -> category percentages
 */
exports.DEFAULT_ROLE_TEMPLATES = {
    // Engineering roles
    software_eng: {
        behavioral: 15,
        technical: 50,
        situational: 30,
        general: 5,
        notes: {
            senior: 'Increase situational to 45% for system design',
            staff: 'Heavy focus on architecture and cross-team leadership',
        },
    },
    devops_eng: {
        behavioral: 15,
        technical: 55,
        situational: 25,
        general: 5,
        notes: {
            senior: 'Focus on incident response and infrastructure design',
        },
    },
    data_scientist: {
        behavioral: 15,
        technical: 50,
        situational: 30,
        general: 5,
        notes: {
            junior: 'SQL, statistics basics, data cleaning',
            senior: 'ML architecture, experimentation strategy',
        },
    },
    // Product roles
    pm: {
        behavioral: 25,
        technical: 20,
        situational: 50,
        general: 5,
        notes: {
            junior: 'Focus on prioritization and metrics',
            senior: 'Product strategy and executive communication',
        },
    },
    ux_designer: {
        behavioral: 20,
        technical: 30,
        situational: 45,
        general: 5,
        notes: {
            senior: 'Design systems and org-wide design vision',
        },
    },
    // Sales roles
    sdr: {
        behavioral: 20,
        technical: 10,
        situational: 60,
        general: 10,
        notes: {
            junior: 'Cold calling, qualification, objection handling',
        },
    },
    ae: {
        behavioral: 20,
        technical: 10,
        situational: 60,
        general: 10,
        notes: {
            senior: 'Enterprise deals, C-level relationships',
        },
    },
    // Operations roles
    ops_manager: {
        behavioral: 25,
        technical: 15,
        situational: 50,
        general: 10,
    },
    project_mgr: {
        behavioral: 25,
        technical: 15,
        situational: 50,
        general: 10,
    },
    // Business roles
    business_analyst: {
        behavioral: 20,
        technical: 30,
        situational: 40,
        general: 10,
    },
    financial_analyst: {
        behavioral: 20,
        technical: 40,
        situational: 35,
        general: 5,
    },
    // Support roles
    csm: {
        behavioral: 30,
        technical: 15,
        situational: 45,
        general: 10,
    },
    hr_manager: {
        behavioral: 35,
        technical: 10,
        situational: 45,
        general: 10,
    },
    // Marketing roles
    marketing_mgr: {
        behavioral: 25,
        technical: 20,
        situational: 45,
        general: 10,
    },
    content_writer: {
        behavioral: 20,
        technical: 30,
        situational: 40,
        general: 10,
    },
};
/**
 * Level adjustments - how difficulty and focus changes with level
 */
exports.LEVEL_ADJUSTMENTS = {
    intern: {
        difficulty_range: [1, 2],
        preferred_question_types: ['general', 'behavioral'],
        depth_expectations: 'Basic understanding, enthusiasm to learn, simple examples from school or personal projects',
    },
    junior: {
        difficulty_range: [1, 3],
        preferred_question_types: ['technical', 'behavioral'],
        depth_expectations: 'Demonstrates fundamentals, can execute defined tasks, shows learning ability',
    },
    mid: {
        difficulty_range: [2, 4],
        preferred_question_types: ['technical', 'situational', 'behavioral'],
        depth_expectations: 'Owns projects independently, handles standard complexity, can explain trade-offs',
    },
    senior: {
        difficulty_range: [3, 5],
        preferred_question_types: ['situational', 'technical', 'behavioral'],
        depth_expectations: 'System-level thinking, mentors others, handles ambiguity, drives decisions',
    },
    staff: {
        difficulty_range: [4, 5],
        preferred_question_types: ['situational', 'behavioral'],
        depth_expectations: 'Cross-team influence, architectural vision, strategic thinking, org-level impact',
    },
    principal: {
        difficulty_range: [4, 5],
        preferred_question_types: ['situational', 'behavioral'],
        depth_expectations: 'Industry thought leadership, company-wide strategy, shapes technical direction',
    },
    manager: {
        difficulty_range: [3, 5],
        preferred_question_types: ['behavioral', 'situational'],
        depth_expectations: 'People leadership, team building, performance management, stakeholder communication',
    },
    director: {
        difficulty_range: [4, 5],
        preferred_question_types: ['behavioral', 'situational'],
        depth_expectations: 'Department leadership, org design, executive stakeholder management, strategic planning',
    },
};
/**
 * Company style adjustments
 */
exports.COMPANY_STYLE_ADJUSTMENTS = {
    faang: {
        focus: ['system_design', 'algorithms', 'leadership'],
        notes: 'Heavy emphasis on system design, scalability, and leadership principles',
    },
    startup: {
        focus: ['adaptability', 'ownership', 'scrappiness'],
        notes: 'Focus on wearing multiple hats, moving fast, and owning outcomes',
    },
    enterprise: {
        focus: ['process', 'stakeholder_management', 'compliance'],
        notes: 'Emphasis on working within established processes and large teams',
    },
    consulting: {
        focus: ['communication', 'client_management', 'problem_solving'],
        notes: 'Client-facing skills, structured problem solving, clear communication',
    },
};
/**
 * Get template for a role, with fallback to default
 */
function getRoleTemplate(role_slug) {
    return (exports.DEFAULT_ROLE_TEMPLATES[role_slug] || {
        behavioral: 25,
        technical: 25,
        situational: 40,
        general: 10,
    });
}
/**
 * Get level adjustment configuration
 */
function getLevelAdjustment(level_slug) {
    return (exports.LEVEL_ADJUSTMENTS[level_slug] || {
        difficulty_range: [2, 4],
        preferred_question_types: ['behavioral', 'situational', 'technical'],
        depth_expectations: 'Demonstrates competence appropriate to the level',
    });
}
/**
 * Calculate actual question counts per category based on template and total count
 */
function calculateCategoryCounts(template, totalQuestions, level_slug) {
    const levelAdj = getLevelAdjustment(level_slug);
    // Adjust percentages based on level
    let adjusted = { ...template };
    // Senior+ levels get more situational questions
    if (['senior', 'staff', 'principal', 'director'].includes(level_slug)) {
        const situationalBoost = 10;
        adjusted = {
            behavioral: Math.max(10, template.behavioral - 5),
            technical: Math.max(10, template.technical - 5),
            situational: Math.min(60, template.situational + situationalBoost),
            general: template.general,
        };
    }
    // Junior levels get more general and behavioral
    if (['intern', 'junior'].includes(level_slug)) {
        adjusted = {
            behavioral: Math.min(35, template.behavioral + 5),
            technical: template.technical,
            situational: Math.max(15, template.situational - 10),
            general: Math.min(15, template.general + 5),
        };
    }
    // Calculate counts
    const total = adjusted.behavioral + adjusted.technical + adjusted.situational + adjusted.general;
    return {
        behavioral: Math.round((adjusted.behavioral / total) * totalQuestions),
        technical: Math.round((adjusted.technical / total) * totalQuestions),
        situational: Math.round((adjusted.situational / total) * totalQuestions),
        general: Math.round((adjusted.general / total) * totalQuestions),
    };
}
/**
 * Get expected depth description for a level
 */
function getExpectedDepth(level_slug) {
    const adj = getLevelAdjustment(level_slug);
    return adj.depth_expectations;
}
/**
 * Check if a tag matches company style focus
 */
function matchesCompanyStyle(tags, company_style) {
    if (!company_style)
        return true;
    const style = exports.COMPANY_STYLE_ADJUSTMENTS[company_style];
    if (!style)
        return true;
    return tags.some((tag) => style.focus.some((focus) => tag.toLowerCase().includes(focus.toLowerCase())));
}
//# sourceMappingURL=templates.js.map