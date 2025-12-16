/**
 * Neon PostgreSQL Database Connection
 * Uses @neondatabase/serverless for connection pooling
 */
export declare const sql: import("@neondatabase/serverless").NeonQueryFunction<false, false>;
/**
 * Execute a parameterized query
 */
export declare function query<T>(queryText: string, params?: unknown[]): Promise<T[]>;
/**
 * Execute a query and return the first result
 */
export declare function queryOne<T>(queryText: string, params?: unknown[]): Promise<T | null>;
/**
 * Health check for database connection
 */
export declare function healthCheck(): Promise<boolean>;
/**
 * Get database statistics
 */
export declare function getStats(): Promise<{
    questions: number;
    roles: number;
    levels: number;
    templates: number;
    followups: number;
}>;
//# sourceMappingURL=neon.d.ts.map