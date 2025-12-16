"use strict";
/**
 * Neon PostgreSQL Database Connection
 * Uses @neondatabase/serverless for connection pooling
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
Object.defineProperty(exports, "__esModule", { value: true });
exports.sql = void 0;
exports.query = query;
exports.queryOne = queryOne;
exports.healthCheck = healthCheck;
exports.getStats = getStats;
const serverless_1 = require("@neondatabase/serverless");
const dotenv = __importStar(require("dotenv"));
dotenv.config({ path: '../.env' });
// Configure neon for better performance
serverless_1.neonConfig.fetchConnectionCache = true;
// Get database URL from environment
const DATABASE_URL = process.env.DATABASE_URL;
if (!DATABASE_URL) {
    throw new Error('DATABASE_URL environment variable is not set');
}
// Create the SQL client
exports.sql = (0, serverless_1.neon)(DATABASE_URL);
/**
 * Execute a parameterized query
 */
async function query(queryText, params = []) {
    try {
        const result = await (0, exports.sql)(queryText, params);
        return result;
    }
    catch (error) {
        console.error('Database query error:', error);
        throw error;
    }
}
/**
 * Execute a query and return the first result
 */
async function queryOne(queryText, params = []) {
    const results = await query(queryText, params);
    return results.length > 0 ? results[0] : null;
}
/**
 * Health check for database connection
 */
async function healthCheck() {
    try {
        await (0, exports.sql) `SELECT 1`;
        return true;
    }
    catch {
        return false;
    }
}
/**
 * Get database statistics
 */
async function getStats() {
    const [questions] = await (0, exports.sql) `SELECT COUNT(*) as count FROM questions`;
    const [roles] = await (0, exports.sql) `SELECT COUNT(*) as count FROM job_roles`;
    const [levels] = await (0, exports.sql) `SELECT COUNT(*) as count FROM levels`;
    const [templates] = await (0, exports.sql) `SELECT COUNT(*) as count FROM role_templates`;
    const [followups] = await (0, exports.sql) `SELECT COUNT(*) as count FROM followups`;
    return {
        questions: Number(questions.count),
        roles: Number(roles.count),
        levels: Number(levels.count),
        templates: Number(templates.count),
        followups: Number(followups.count),
    };
}
//# sourceMappingURL=neon.js.map