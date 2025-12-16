/**
 * Neon PostgreSQL Database Connection
 * Uses @neondatabase/serverless for connection pooling
 */

import { neon, neonConfig } from '@neondatabase/serverless';
import * as dotenv from 'dotenv';

dotenv.config({ path: '../.env' });

// Note: fetchConnectionCache is now always true by default

// Get database URL from environment
const DATABASE_URL = process.env.DATABASE_URL;

if (!DATABASE_URL) {
  throw new Error('DATABASE_URL environment variable is not set');
}

// Create the SQL client
export const sql = neon(DATABASE_URL);

/**
 * Execute a parameterized query
 */
export async function query<T>(
  queryText: string,
  params: unknown[] = []
): Promise<T[]> {
  try {
    const result = await sql(queryText, params);
    return result as T[];
  } catch (error) {
    console.error('Database query error:', error);
    throw error;
  }
}

/**
 * Execute a query and return the first result
 */
export async function queryOne<T>(
  queryText: string,
  params: unknown[] = []
): Promise<T | null> {
  const results = await query<T>(queryText, params);
  return results.length > 0 ? results[0] : null;
}

/**
 * Health check for database connection
 */
export async function healthCheck(): Promise<boolean> {
  try {
    await sql`SELECT 1`;
    return true;
  } catch {
    return false;
  }
}

/**
 * Get database statistics
 */
export async function getStats(): Promise<{
  questions: number;
  roles: number;
  levels: number;
  templates: number;
  followups: number;
}> {
  const [questions] = await sql`SELECT COUNT(*) as count FROM questions`;
  const [roles] = await sql`SELECT COUNT(*) as count FROM job_roles`;
  const [levels] = await sql`SELECT COUNT(*) as count FROM levels`;
  const [templates] = await sql`SELECT COUNT(*) as count FROM role_templates`;
  const [followups] = await sql`SELECT COUNT(*) as count FROM followups`;

  return {
    questions: Number(questions.count),
    roles: Number(roles.count),
    levels: Number(levels.count),
    templates: Number(templates.count),
    followups: Number(followups.count),
  };
}
