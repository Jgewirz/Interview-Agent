"use strict";
/**
 * Interview Agent - CLI Entry Point
 * Generates realistic mock interview sessions from database
 *
 * Usage:
 *   npm run dev -- '{"role_slug":"software_eng","level_slug":"senior"}'
 *   npm run dev -- --role software_eng --level senior --count 12
 */
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __exportStar = (this && this.__exportStar) || function(m, exports) {
    for (var p in m) if (p !== "default" && !Object.prototype.hasOwnProperty.call(exports, p)) __createBinding(exports, m, p);
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.getAllLevels = exports.getAllRoles = exports.getFollowups = exports.searchQuestions = exports.validateNoHallucination = exports.validateSession = exports.validateInput = exports.assembleInterviewSession = void 0;
const dotenv = __importStar(require("dotenv"));
dotenv.config({ path: '../.env' });
const assemble_1 = require("./logic/assemble");
const validate_1 = require("./logic/validate");
const neon_1 = require("./db/neon");
const search_1 = require("./retrieval/search");
/**
 * Parse CLI arguments
 */
function parseArgs(args) {
    // Check for special commands
    if (args.includes('--roles') || args.includes('roles')) {
        return { command: 'list-roles' };
    }
    if (args.includes('--levels') || args.includes('levels')) {
        return { command: 'list-levels' };
    }
    if (args.includes('--stats') || args.includes('stats')) {
        return { command: 'stats' };
    }
    if (args.includes('--help') || args.includes('-h')) {
        return { command: 'help' };
    }
    // Try to parse as JSON first
    const jsonArg = args.find((a) => a.startsWith('{'));
    if (jsonArg) {
        try {
            return JSON.parse(jsonArg);
        }
        catch {
            console.error('Invalid JSON input');
            process.exit(1);
        }
    }
    // Parse flag-style arguments
    const input = {
        role_slug: '',
        level_slug: '',
    };
    for (let i = 0; i < args.length; i++) {
        const arg = args[i];
        const next = args[i + 1];
        switch (arg) {
            case '--role':
            case '-r':
                input.role_slug = next || '';
                i++;
                break;
            case '--level':
            case '-l':
                input.level_slug = next || '';
                i++;
                break;
            case '--count':
            case '-c':
                input.question_count = parseInt(next || '10', 10);
                i++;
                break;
            case '--time':
            case '-t':
                input.interview_length_minutes = parseInt(next || '30', 10);
                i++;
                break;
            case '--style':
            case '-s':
                input.company_style = next;
                i++;
                break;
            case '--tags':
                input.focus_tags = next?.split(',') || [];
                i++;
                break;
        }
    }
    return input;
}
/**
 * Print help
 */
function printHelp() {
    console.log(`
Interview Agent - Generate Mock Interview Sessions
===================================================

Usage:
  npm run dev -- [options]
  npm run dev -- '{"role_slug":"software_eng","level_slug":"senior"}'

Options:
  --role, -r    Role slug (e.g., software_eng, pm, sdr)
  --level, -l   Level slug (e.g., junior, mid, senior, staff)
  --count, -c   Number of questions (default: 10)
  --time, -t    Interview length in minutes (default: 30)
  --style, -s   Company style (faang, startup, enterprise, consulting)
  --tags        Focus tags, comma-separated (e.g., system_design,leadership)

Commands:
  --roles       List all available roles
  --levels      List all available levels
  --stats       Show database statistics
  --help, -h    Show this help

Examples:
  npm run dev -- --role software_eng --level senior --count 12
  npm run dev -- --role pm --level mid --style faang --tags product_sense
  npm run dev -- '{"role_slug":"ae","level_slug":"mid","company_style":"startup"}'
`);
}
/**
 * List available roles
 */
async function listRoles() {
    const roles = await (0, search_1.getAllRoles)();
    console.log('\nAvailable Roles:');
    console.log('================');
    for (const role of roles) {
        console.log(`  ${role.slug.padEnd(20)} - ${role.name} (${role.industry})`);
    }
    console.log(`\nTotal: ${roles.length} roles\n`);
}
/**
 * List available levels
 */
async function listLevels() {
    const levels = await (0, search_1.getAllLevels)();
    console.log('\nAvailable Levels:');
    console.log('=================');
    for (const level of levels) {
        const exp = level.years_experience_max
            ? `${level.years_experience_min}-${level.years_experience_max} years`
            : `${level.years_experience_min}+ years`;
        console.log(`  ${level.slug.padEnd(12)} - ${level.name} (${exp}, difficulty ${level.difficulty_min}-${level.difficulty_max})`);
    }
    console.log(`\nTotal: ${levels.length} levels\n`);
}
/**
 * Show database stats
 */
async function showStats() {
    const stats = await (0, neon_1.getStats)();
    console.log('\nDatabase Statistics:');
    console.log('====================');
    console.log(`  Questions:   ${stats.questions}`);
    console.log(`  Roles:       ${stats.roles}`);
    console.log(`  Levels:      ${stats.levels}`);
    console.log(`  Templates:   ${stats.templates}`);
    console.log(`  Follow-ups:  ${stats.followups}`);
    console.log('');
}
/**
 * Format output for console
 */
function formatOutput(result) {
    return JSON.stringify(result, null, 2);
}
/**
 * Main entry point
 */
async function main() {
    const args = process.argv.slice(2);
    if (args.length === 0) {
        printHelp();
        return;
    }
    const parsed = parseArgs(args);
    // Handle commands
    if ('command' in parsed) {
        switch (parsed.command) {
            case 'help':
                printHelp();
                return;
            case 'list-roles':
                await listRoles();
                return;
            case 'list-levels':
                await listLevels();
                return;
            case 'stats':
                await showStats();
                return;
        }
    }
    const input = parsed;
    // Validate input
    const inputValidation = (0, validate_1.validateInput)(input);
    if (!inputValidation.valid) {
        console.error('Input validation failed:');
        for (const error of inputValidation.errors) {
            console.error(`  - ${error}`);
        }
        process.exit(1);
    }
    // Check database connection
    const dbHealthy = await (0, neon_1.healthCheck)();
    if (!dbHealthy) {
        console.error('Database connection failed. Check DATABASE_URL in .env');
        process.exit(1);
    }
    console.error(`Generating interview session for ${input.role_slug} (${input.level_slug})...`);
    // Generate session
    const result = await (0, assemble_1.assembleInterviewSession)(input);
    // Check if it's an error result
    if ('status' in result && result.status === 'insufficient_db_coverage') {
        console.error('\nInsufficient database coverage:');
        for (const area of result.missing_areas) {
            console.error(`  - ${area}`);
        }
        console.error('\nSuggested relaxations:');
        for (const suggestion of result.suggested_relaxations) {
            console.error(`  - ${suggestion}`);
        }
        // Still output the result as JSON
        console.log(formatOutput(result));
        process.exit(1);
    }
    // Validate the session
    const validation = await (0, validate_1.validateSession)(result);
    if (!validation.noHallucination) {
        console.error('CRITICAL: Session failed no-hallucination check!');
        process.exit(1);
    }
    if (validation.structureWarnings.length > 0) {
        console.error('\nStructure warnings:');
        for (const warning of validation.structureWarnings) {
            console.error(`  - ${warning}`);
        }
    }
    // Output the session
    console.log(formatOutput(result));
    console.error(`\n${validation.summary}`);
    console.error(`Questions: ${result.session.length}`);
    console.error(`Coverage: ${JSON.stringify(result.meta.coverage)}`);
}
// Run main
main().catch((error) => {
    console.error('Error:', error.message);
    process.exit(1);
});
// Export for programmatic use
var assemble_2 = require("./logic/assemble");
Object.defineProperty(exports, "assembleInterviewSession", { enumerable: true, get: function () { return assemble_2.assembleInterviewSession; } });
var validate_2 = require("./logic/validate");
Object.defineProperty(exports, "validateInput", { enumerable: true, get: function () { return validate_2.validateInput; } });
Object.defineProperty(exports, "validateSession", { enumerable: true, get: function () { return validate_2.validateSession; } });
Object.defineProperty(exports, "validateNoHallucination", { enumerable: true, get: function () { return validate_2.validateNoHallucination; } });
var search_2 = require("./retrieval/search");
Object.defineProperty(exports, "searchQuestions", { enumerable: true, get: function () { return search_2.searchQuestions; } });
Object.defineProperty(exports, "getFollowups", { enumerable: true, get: function () { return search_2.getFollowups; } });
Object.defineProperty(exports, "getAllRoles", { enumerable: true, get: function () { return search_2.getAllRoles; } });
Object.defineProperty(exports, "getAllLevels", { enumerable: true, get: function () { return search_2.getAllLevels; } });
__exportStar(require("./types"), exports);
//# sourceMappingURL=index.js.map