/**
 * Tests for validation and guardrails
 */

import { validateInput, validateSessionStructure, validateRubricsPresent } from '../src/logic/validate';
import { InterviewSession, SessionQuestion } from '../src/types';

describe('Validation', () => {
  describe('validateInput', () => {
    it('should pass valid input', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
      });
      expect(result.valid).toBe(true);
      expect(result.errors).toHaveLength(0);
    });

    it('should fail missing role_slug', () => {
      const result = validateInput({
        role_slug: '',
        level_slug: 'senior',
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('role_slug'))).toBe(true);
    });

    it('should fail missing level_slug', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: '',
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('level_slug'))).toBe(true);
    });

    it('should fail invalid question_count', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
        question_count: 100,
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('question_count'))).toBe(true);
    });

    it('should fail invalid interview_length_minutes', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
        interview_length_minutes: 200,
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('interview_length_minutes'))).toBe(true);
    });

    it('should fail invalid company_style', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
        company_style: 'invalid_style',
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('company_style'))).toBe(true);
    });

    it('should pass valid company_style', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
        company_style: 'faang',
      });
      expect(result.valid).toBe(true);
    });

    it('should fail invalid focus_tags type', () => {
      const result = validateInput({
        role_slug: 'software_eng',
        level_slug: 'senior',
        focus_tags: 'not_an_array' as unknown as string[],
      });
      expect(result.valid).toBe(false);
      expect(result.errors.some((e) => e.includes('focus_tags'))).toBe(true);
    });
  });

  describe('validateSessionStructure', () => {
    const createMockSession = (sections: string[]): InterviewSession => ({
      meta: {
        role_slug: 'software_eng',
        level_slug: 'senior',
        role_name: 'Software Engineer',
        level_name: 'Senior',
        interview_length_minutes: 30,
        question_count: sections.length,
        template_used: 'default',
        coverage: { behavioral: 1, technical: 2, situational: 1, general: 0 },
      },
      session: sections.map(
        (section, i): SessionQuestion => ({
          order: i + 1,
          section: section as 'warmup' | 'core' | 'depth' | 'wrapup',
          question_id: `q${i}`,
          category: 'behavioral',
          question_text: `Question ${i}`,
          competency: ['teamwork'],
          expected_depth_by_level: 'Expected depth',
          rubric_good_signals: ['Good signal'],
          rubric_red_flags: ['Red flag'],
          followups: [],
          timebox_minutes: 3,
        })
      ),
      notes_for_interviewer: [],
    });

    it('should pass well-structured session', () => {
      const session = createMockSession(['warmup', 'core', 'core', 'depth', 'wrapup']);
      const result = validateSessionStructure(session);
      expect(result.valid).toBe(true);
      expect(result.warnings.length).toBeLessThanOrEqual(1);
    });

    it('should warn on missing warmup', () => {
      const session = createMockSession(['core', 'core', 'depth', 'wrapup']);
      const result = validateSessionStructure(session);
      expect(result.warnings.some((w) => w.includes('warmup'))).toBe(true);
    });

    it('should warn on missing wrapup', () => {
      const session = createMockSession(['warmup', 'core', 'core', 'depth']);
      const result = validateSessionStructure(session);
      expect(result.warnings.some((w) => w.includes('wrapup'))).toBe(true);
    });

    it('should warn on out-of-order sections', () => {
      const session = createMockSession(['warmup', 'depth', 'core', 'wrapup']);
      const result = validateSessionStructure(session);
      expect(result.warnings.some((w) => w.includes('section'))).toBe(true);
    });
  });

  describe('validateRubricsPresent', () => {
    it('should pass when all questions have rubrics', () => {
      const session: InterviewSession = {
        meta: {
          role_slug: 'software_eng',
          level_slug: 'senior',
          role_name: 'Software Engineer',
          level_name: 'Senior',
          interview_length_minutes: 30,
          question_count: 1,
          template_used: 'default',
          coverage: { behavioral: 1, technical: 0, situational: 0, general: 0 },
        },
        session: [
          {
            order: 1,
            section: 'core',
            question_id: 'q1',
            category: 'behavioral',
            question_text: 'Question 1',
            competency: ['teamwork'],
            expected_depth_by_level: 'Expected',
            rubric_good_signals: ['Good signal'],
            rubric_red_flags: ['Red flag'],
            followups: [],
            timebox_minutes: 3,
          },
        ],
        notes_for_interviewer: [],
      };

      const result = validateRubricsPresent(session);
      expect(result.complete).toBe(true);
      expect(result.questionsWithoutRubrics).toHaveLength(0);
    });

    it('should identify questions without rubrics', () => {
      const session: InterviewSession = {
        meta: {
          role_slug: 'software_eng',
          level_slug: 'senior',
          role_name: 'Software Engineer',
          level_name: 'Senior',
          interview_length_minutes: 30,
          question_count: 2,
          template_used: 'default',
          coverage: { behavioral: 2, technical: 0, situational: 0, general: 0 },
        },
        session: [
          {
            order: 1,
            section: 'core',
            question_id: 'q1',
            category: 'behavioral',
            question_text: 'Question 1',
            competency: ['teamwork'],
            expected_depth_by_level: 'Expected',
            rubric_good_signals: [],
            rubric_red_flags: [],
            followups: [],
            timebox_minutes: 3,
          },
          {
            order: 2,
            section: 'core',
            question_id: 'q2',
            category: 'behavioral',
            question_text: 'Question 2',
            competency: ['teamwork'],
            expected_depth_by_level: 'Expected',
            rubric_good_signals: ['Good'],
            rubric_red_flags: [],
            followups: [],
            timebox_minutes: 3,
          },
        ],
        notes_for_interviewer: [],
      };

      const result = validateRubricsPresent(session);
      expect(result.complete).toBe(false);
      expect(result.questionsWithoutRubrics).toContain('q1');
      expect(result.questionsWithoutRubrics).not.toContain('q2');
    });
  });
});
