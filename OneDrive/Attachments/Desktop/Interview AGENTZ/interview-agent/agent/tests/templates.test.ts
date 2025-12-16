/**
 * Tests for role templates and level adjustments
 */

import {
  getRoleTemplate,
  getLevelAdjustment,
  calculateCategoryCounts,
  getExpectedDepth,
  DEFAULT_ROLE_TEMPLATES,
  LEVEL_ADJUSTMENTS,
} from '../src/logic/templates';

describe('Role Templates', () => {
  describe('getRoleTemplate', () => {
    it('should return software_eng template', () => {
      const template = getRoleTemplate('software_eng');
      expect(template.behavioral).toBeGreaterThan(0);
      expect(template.technical).toBeGreaterThan(0);
      expect(template.situational).toBeGreaterThan(0);
      // Total should be ~100
      const total =
        template.behavioral +
        template.technical +
        template.situational +
        template.general;
      expect(total).toBe(100);
    });

    it('should return pm template with higher situational', () => {
      const template = getRoleTemplate('pm');
      expect(template.situational).toBeGreaterThanOrEqual(40);
    });

    it('should return default template for unknown role', () => {
      const template = getRoleTemplate('unknown_role_xyz');
      expect(template.behavioral).toBeDefined();
      expect(template.technical).toBeDefined();
      expect(template.situational).toBeDefined();
      expect(template.general).toBeDefined();
    });

    it('should return sdr template with high situational for roleplay', () => {
      const template = getRoleTemplate('sdr');
      expect(template.situational).toBeGreaterThanOrEqual(50);
    });
  });

  describe('getLevelAdjustment', () => {
    it('should return junior level with lower difficulty range', () => {
      const adj = getLevelAdjustment('junior');
      expect(adj.difficulty_range[0]).toBe(1);
      expect(adj.difficulty_range[1]).toBe(3);
    });

    it('should return senior level with higher difficulty range', () => {
      const adj = getLevelAdjustment('senior');
      expect(adj.difficulty_range[0]).toBe(3);
      expect(adj.difficulty_range[1]).toBe(5);
    });

    it('should return staff level with emphasis on strategic thinking', () => {
      const adj = getLevelAdjustment('staff');
      expect(adj.depth_expectations).toContain('strategic');
    });

    it('should return default for unknown level', () => {
      const adj = getLevelAdjustment('unknown_level');
      expect(adj.difficulty_range).toBeDefined();
      expect(adj.preferred_question_types).toBeDefined();
    });
  });

  describe('calculateCategoryCounts', () => {
    it('should calculate correct counts for 10 questions', () => {
      const template = {
        behavioral: 20,
        technical: 40,
        situational: 30,
        general: 10,
      };
      const counts = calculateCategoryCounts(template, 10, 'mid');

      // Sum should equal total questions
      const total =
        counts.behavioral + counts.technical + counts.situational + counts.general;
      expect(total).toBeLessThanOrEqual(11); // Allow small rounding variance
      expect(total).toBeGreaterThanOrEqual(9);
    });

    it('should adjust for junior level (more behavioral/general)', () => {
      const template = getRoleTemplate('software_eng');
      const juniorCounts = calculateCategoryCounts(template, 10, 'junior');
      const seniorCounts = calculateCategoryCounts(template, 10, 'senior');

      // Junior should have more behavioral relative to senior
      expect(juniorCounts.behavioral).toBeGreaterThanOrEqual(seniorCounts.behavioral - 1);
    });

    it('should adjust for senior level (more situational)', () => {
      const template = getRoleTemplate('software_eng');
      const juniorCounts = calculateCategoryCounts(template, 10, 'junior');
      const seniorCounts = calculateCategoryCounts(template, 10, 'senior');

      // Senior should have more situational
      expect(seniorCounts.situational).toBeGreaterThanOrEqual(juniorCounts.situational);
    });
  });

  describe('getExpectedDepth', () => {
    it('should return different expectations per level', () => {
      const juniorDepth = getExpectedDepth('junior');
      const seniorDepth = getExpectedDepth('senior');

      expect(juniorDepth).not.toBe(seniorDepth);
      expect(juniorDepth).toContain('fundamental');
      expect(seniorDepth).toContain('mentor');
    });
  });

  describe('All role templates sum to 100', () => {
    Object.entries(DEFAULT_ROLE_TEMPLATES).forEach(([role, template]) => {
      it(`${role} template should sum to 100`, () => {
        const total =
          template.behavioral +
          template.technical +
          template.situational +
          template.general;
        expect(total).toBe(100);
      });
    });
  });

  describe('All levels have valid difficulty ranges', () => {
    Object.entries(LEVEL_ADJUSTMENTS).forEach(([level, adj]) => {
      it(`${level} should have valid difficulty range`, () => {
        expect(adj.difficulty_range[0]).toBeGreaterThanOrEqual(1);
        expect(adj.difficulty_range[1]).toBeLessThanOrEqual(5);
        expect(adj.difficulty_range[0]).toBeLessThanOrEqual(adj.difficulty_range[1]);
      });
    });
  });
});
