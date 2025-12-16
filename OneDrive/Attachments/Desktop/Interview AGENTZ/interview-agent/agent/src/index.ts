/**
 * Interview Agent - CLI Entry Point
 * Generates realistic mock interview sessions from database
 *
 * Usage:
 *   npm run dev -- '{"role_slug":"software_eng","level_slug":"senior"}'
 *   npm run dev -- --role software_eng --level senior --count 12
 */

import * as dotenv from 'dotenv';
dotenv.config({ path: '../.env' });

import { UserInput, InterviewSession, InsufficientCoverageError } from './types';
import { assembleInterviewSession } from './logic/assemble';
import { validateInput, validateSession } from './logic/validate';
import { healthCheck, getStats } from './db/neon';
import { getAllRoles, getAllLevels } from './retrieval/search';

/**
 * Parse CLI arguments
 */
function parseArgs(args: string[]): UserInput | { command: string } {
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
      return JSON.parse(jsonArg) as UserInput;
    } catch {
      console.error('Invalid JSON input');
      process.exit(1);
    }
  }

  // Parse flag-style arguments
  const input: UserInput = {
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
function printHelp(): void {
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
async function listRoles(): Promise<void> {
  const roles = await getAllRoles();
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
async function listLevels(): Promise<void> {
  const levels = await getAllLevels();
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
async function showStats(): Promise<void> {
  const stats = await getStats();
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
function formatOutput(result: InterviewSession | InsufficientCoverageError): string {
  return JSON.stringify(result, null, 2);
}

/**
 * Main entry point
 */
async function main(): Promise<void> {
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

  const input = parsed as UserInput;

  // Validate input
  const inputValidation = validateInput(input);
  if (!inputValidation.valid) {
    console.error('Input validation failed:');
    for (const error of inputValidation.errors) {
      console.error(`  - ${error}`);
    }
    process.exit(1);
  }

  // Check database connection
  const dbHealthy = await healthCheck();
  if (!dbHealthy) {
    console.error('Database connection failed. Check DATABASE_URL in .env');
    process.exit(1);
  }

  console.error(`Generating interview session for ${input.role_slug} (${input.level_slug})...`);

  // Generate session
  const result = await assembleInterviewSession(input);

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
  const validation = await validateSession(result as InterviewSession);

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
  console.error(`Questions: ${(result as InterviewSession).session.length}`);
  console.error(
    `Coverage: ${JSON.stringify((result as InterviewSession).meta.coverage)}`
  );
}

// Run main
main().catch((error) => {
  console.error('Error:', error.message);
  process.exit(1);
});

// Export for programmatic use
export { assembleInterviewSession } from './logic/assemble';
export { validateInput, validateSession, validateNoHallucination } from './logic/validate';
export { searchQuestions, getFollowups, getAllRoles, getAllLevels } from './retrieval/search';
export * from './types';
