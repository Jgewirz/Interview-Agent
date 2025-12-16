/**
 * Validation and Guardrails
 * Ensures interview sessions are valid and no hallucination occurs
 */
import { InterviewSession, UserInput } from '../types';
/**
 * Validate that all questions in session exist in database
 * This is the core "no hallucination" check
 */
export declare function validateNoHallucination(session: InterviewSession): Promise<{
    valid: boolean;
    invalidQuestions: {
        id: string;
        reason: string;
    }[];
}>;
/**
 * Validate user input
 */
export declare function validateInput(input: UserInput): {
    valid: boolean;
    errors: string[];
};
/**
 * Validate session structure
 */
export declare function validateSessionStructure(session: InterviewSession): {
    valid: boolean;
    warnings: string[];
};
/**
 * Validate rubrics are present
 */
export declare function validateRubricsPresent(session: InterviewSession): {
    complete: boolean;
    questionsWithoutRubrics: string[];
};
/**
 * Full validation suite
 */
export declare function validateSession(session: InterviewSession): Promise<{
    valid: boolean;
    noHallucination: boolean;
    structureWarnings: string[];
    rubricsComplete: boolean;
    summary: string;
}>;
//# sourceMappingURL=validate.d.ts.map