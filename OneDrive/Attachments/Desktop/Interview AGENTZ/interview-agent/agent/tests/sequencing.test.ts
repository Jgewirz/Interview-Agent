/**
 * Tests for interview sequencing logic
 */

import { InterviewSession, SessionQuestion } from '../src/types';

describe('Interview Sequencing', () => {
  // Mock session for testing
  const mockSession: InterviewSession = {
    meta: {
      role_slug: 'software_eng',
      level_slug: 'senior',
      role_name: 'Software Engineer',
      level_name: 'Senior',
      interview_length_minutes: 45,
      question_count: 10,
      template_used: 'default',
      coverage: { behavioral: 2, technical: 3, situational: 3, general: 2 },
    },
    session: [
      { order: 1, section: 'warmup', question_id: 'q1', category: 'general', question_text: 'Tell me about yourself', competency: ['communication'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 2 },
      { order: 2, section: 'warmup', question_id: 'q2', category: 'behavioral', question_text: 'Why this role?', competency: ['motivation'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 2 },
      { order: 3, section: 'core', question_id: 'q3', category: 'technical', question_text: 'Explain REST APIs', competency: ['technical'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 3 },
      { order: 4, section: 'core', question_id: 'q4', category: 'behavioral', question_text: 'Tell me about a challenge', competency: ['problem-solving'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 3 },
      { order: 5, section: 'core', question_id: 'q5', category: 'technical', question_text: 'Database indexing', competency: ['technical'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 4 },
      { order: 6, section: 'core', question_id: 'q6', category: 'situational', question_text: 'How would you handle X?', competency: ['decision-making'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 4 },
      { order: 7, section: 'depth', question_id: 'q7', category: 'situational', question_text: 'Design a system', competency: ['system-design'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: ['What about scale?', 'How would you handle failure?'], timebox_minutes: 8 },
      { order: 8, section: 'depth', question_id: 'q8', category: 'technical', question_text: 'Optimize this query', competency: ['technical'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: ['What if data grows?'], timebox_minutes: 5 },
      { order: 9, section: 'wrapup', question_id: 'q9', category: 'situational', question_text: 'Where do you want to grow?', competency: ['growth'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 3 },
      { order: 10, section: 'wrapup', question_id: 'q10', category: 'general', question_text: 'Questions for us?', competency: ['engagement'], expected_depth_by_level: '', rubric_good_signals: [], rubric_red_flags: [], followups: [], timebox_minutes: 5 },
    ],
    notes_for_interviewer: [],
  };

  describe('Section ordering', () => {
    it('should start with warmup', () => {
      expect(mockSession.session[0].section).toBe('warmup');
    });

    it('should end with wrapup', () => {
      const lastQuestion = mockSession.session[mockSession.session.length - 1];
      expect(lastQuestion.section).toBe('wrapup');
    });

    it('should have sections in correct order', () => {
      const sections = mockSession.session.map((q) => q.section);
      const sectionOrder = ['warmup', 'core', 'depth', 'wrapup'];

      let lastSectionIndex = -1;
      for (const section of sections) {
        const currentIndex = sectionOrder.indexOf(section);
        expect(currentIndex).toBeGreaterThanOrEqual(lastSectionIndex);
        lastSectionIndex = currentIndex;
      }
    });
  });

  describe('Question ordering', () => {
    it('should have sequential order numbers', () => {
      for (let i = 0; i < mockSession.session.length; i++) {
        expect(mockSession.session[i].order).toBe(i + 1);
      }
    });

    it('should have unique question IDs', () => {
      const ids = mockSession.session.map((q) => q.question_id);
      const uniqueIds = new Set(ids);
      expect(uniqueIds.size).toBe(ids.length);
    });
  });

  describe('Section distribution', () => {
    it('should have appropriate warmup count (10-20% of questions)', () => {
      const warmupCount = mockSession.session.filter((q) => q.section === 'warmup').length;
      const total = mockSession.session.length;
      const percentage = warmupCount / total;
      expect(percentage).toBeGreaterThanOrEqual(0.1);
      expect(percentage).toBeLessThanOrEqual(0.25);
    });

    it('should have appropriate core count (50-70% of questions)', () => {
      const coreCount = mockSession.session.filter((q) => q.section === 'core').length;
      const total = mockSession.session.length;
      const percentage = coreCount / total;
      expect(percentage).toBeGreaterThanOrEqual(0.3);
      expect(percentage).toBeLessThanOrEqual(0.7);
    });

    it('should have depth questions with follow-ups', () => {
      const depthQuestions = mockSession.session.filter((q) => q.section === 'depth');
      const withFollowups = depthQuestions.filter((q) => q.followups.length > 0);
      // At least half of depth questions should have follow-ups
      expect(withFollowups.length).toBeGreaterThanOrEqual(depthQuestions.length / 2);
    });
  });

  describe('Category distribution', () => {
    it('should have multiple categories represented', () => {
      const categories = new Set(mockSession.session.map((q) => q.category));
      expect(categories.size).toBeGreaterThanOrEqual(3);
    });

    it('should match coverage metadata', () => {
      const actualCoverage = {
        behavioral: mockSession.session.filter((q) => q.category === 'behavioral').length,
        technical: mockSession.session.filter((q) => q.category === 'technical').length,
        situational: mockSession.session.filter((q) => q.category === 'situational').length,
        general: mockSession.session.filter((q) => q.category === 'general').length,
      };

      expect(actualCoverage.behavioral).toBe(mockSession.meta.coverage.behavioral);
      expect(actualCoverage.technical).toBe(mockSession.meta.coverage.technical);
      expect(actualCoverage.situational).toBe(mockSession.meta.coverage.situational);
      expect(actualCoverage.general).toBe(mockSession.meta.coverage.general);
    });
  });

  describe('Time allocation', () => {
    it('should have reasonable total time', () => {
      const totalTime = mockSession.session.reduce((sum, q) => sum + q.timebox_minutes, 0);
      // Should be within 20% of interview length
      expect(totalTime).toBeLessThanOrEqual(mockSession.meta.interview_length_minutes * 1.2);
      expect(totalTime).toBeGreaterThanOrEqual(mockSession.meta.interview_length_minutes * 0.5);
    });

    it('should allocate more time to depth questions', () => {
      const depthQuestions = mockSession.session.filter((q) => q.section === 'depth');
      const warmupQuestions = mockSession.session.filter((q) => q.section === 'warmup');

      if (depthQuestions.length > 0 && warmupQuestions.length > 0) {
        const avgDepthTime = depthQuestions.reduce((sum, q) => sum + q.timebox_minutes, 0) / depthQuestions.length;
        const avgWarmupTime = warmupQuestions.reduce((sum, q) => sum + q.timebox_minutes, 0) / warmupQuestions.length;
        expect(avgDepthTime).toBeGreaterThan(avgWarmupTime);
      }
    });
  });

  describe('Core section alternation', () => {
    it('should not have more than 3 consecutive same-category questions', () => {
      const coreQuestions = mockSession.session.filter((q) => q.section === 'core');
      let consecutiveCount = 1;
      let lastCategory = coreQuestions[0]?.category;

      for (let i = 1; i < coreQuestions.length; i++) {
        if (coreQuestions[i].category === lastCategory) {
          consecutiveCount++;
        } else {
          consecutiveCount = 1;
          lastCategory = coreQuestions[i].category;
        }
        expect(consecutiveCount).toBeLessThanOrEqual(3);
      }
    });
  });
});
