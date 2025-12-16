# Interview Agent - Guideline Gap Analysis

## Executive Summary

This document analyzes the current implementation against the 8 core guidelines. The project has a **solid foundation** with key guardrails in place, but requires significant work on **scoring calibration**, **user profiles**, **applicability mapping**, and **training plan generation**.

---

## Guideline 1: Core Principle - LLM Isolation from Question Creation

### STATUS: MOSTLY IMPLEMENTED

**What EXISTS:**
- `validate.ts:validateNoHallucination()` - Checks all question IDs exist in DB and text matches exactly
- API layer calls TypeScript agent which only retrieves from DB
- `search.ts` functions only pull from database, never generate content
- Hard reject if question_text doesn't match DB (`validate.ts:46-52`)

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| API-level hallucination gate | HIGH | No middleware in Python API to reject responses with non-DB questions |
| Score_answer isolation | HIGH | No controlled scoring routine that validates rubric anchors from DB |
| Rubric enforcement | MEDIUM | LLM could theoretically score outside DB-defined anchors |

**TODO:**
```
[ ] Add middleware to api/main.py that validates all question_text in responses against DB
[ ] Create score_answer() function that ONLY uses DB rubric anchors for scoring
[ ] Add validation that dimension scores match scoring_rubrics table definitions
```

---

## Guideline 2: Database Schema Requirements

### STATUS: PARTIALLY IMPLEMENTED

**What EXISTS:**

| Entity | Table | Status |
|--------|-------|--------|
| Users | `users` | EXISTS |
| Questions | `questions` | EXISTS |
| Role/Level taxonomy | `job_roles`, `levels` | EXISTS |
| Question targeting | `question_targets` | EXISTS (but not populated) |
| Role templates | `role_templates` | EXISTS |
| Rubrics | `scoring_rubrics` | EXISTS (but sparse) |
| Sessions/Answers | `interview_sessions`, `responses`, `response_scores` | EXISTS |
| Progress | `user_category_progress`, `progress_history` | EXISTS |

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| Profiles table | CRITICAL | No `profiles` table for user intake form data |
| Industry taxonomy | HIGH | `industries` table missing (only `industry` text on job_roles) |
| Company types table | HIGH | No `company_types` normalized table |
| Competency model | HIGH | No `competencies` table for structured competency tracking |
| Question applicability populated | HIGH | `question_targets` table exists but is empty |
| Anchored rubric criteria | HIGH | `scoring_rubrics.level_X_criteria` mostly NULL |
| Interview stage field | MEDIUM | No `stage` (screen/onsite/bar_raiser) on questions |
| Example graded answers | MEDIUM | `ideal_answers` table exists but likely empty |
| Practice plans table | MEDIUM | No table for storing personalized drill plans |

**TODO:**
```sql
[ ] CREATE TABLE profiles (
        id UUID PRIMARY KEY,
        user_id UUID REFERENCES users(id),
        role_slug TEXT NOT NULL,
        industry_slug TEXT,
        level_slug TEXT NOT NULL,
        company_type TEXT CHECK (company_type IN ('faang', 'startup', 'enterprise', 'consulting')),
        goals TEXT[], -- 'get_hired', 'promotion', 'switching_fields'
        focus_areas TEXT[], -- 'system_design', 'behavioral', etc.
        constraints JSONB DEFAULT '{}'
    );

[ ] CREATE TABLE industries (
        id UUID PRIMARY KEY,
        slug TEXT UNIQUE,
        name TEXT,
        parent_industry_id UUID REFERENCES industries(id)
    );

[ ] CREATE TABLE company_types (
        id UUID PRIMARY KEY,
        slug TEXT UNIQUE,
        name TEXT,
        focus_areas TEXT[],
        notes TEXT
    );

[ ] CREATE TABLE competencies (
        id UUID PRIMARY KEY,
        slug TEXT UNIQUE,
        name TEXT,
        category TEXT, -- 'technical', 'behavioral', 'leadership'
        description TEXT
    );

[ ] CREATE TABLE practice_plans (
        id UUID PRIMARY KEY,
        user_id UUID REFERENCES users(id),
        gap_competencies TEXT[],
        recommended_question_ids UUID[],
        created_at TIMESTAMPTZ DEFAULT NOW(),
        expires_at TIMESTAMPTZ
    );

[ ] Add interview_stage TEXT CHECK (stage IN ('screen', 'phone', 'onsite', 'hiring_manager', 'bar_raiser')) to questions

[ ] Populate question_targets with role+level weights for all questions

[ ] Populate scoring_rubrics with level-anchored criteria (level_1, level_3, level_5, level_7, level_10)
```

---

## Guideline 3: Retrieval - Constraint-Based Filtering

### STATUS: PARTIALLY IMPLEMENTED

**What EXISTS:**
- `search.ts:searchQuestions()` filters by: role_slug, level_slug, difficulty_min/max, category, tags
- `search.ts:getQuestionsByCategory()` respects level difficulty ranges
- `assemble.ts` uses template percentages for category mix
- Random ordering with role prioritization

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| Industry filter | HIGH | No filtering by `industry` |
| Company type filter | HIGH | No filtering by `company_type` |
| Interview stage filter | MEDIUM | No filtering by `stage` |
| Weight-based ranking | HIGH | Not using `question_targets.weight` |
| Provenance tracking | MEDIUM | Not storing `why_selected` per question |
| Coverage check with explicit error | MEDIUM | Returns partial session, doesn't enumerate missing |

**What's CORRECT:**
- Hard filter enforcement in backend (not in prompt)
- Template selection is deterministic via `templates.ts`
- Role+level are required filters

**TODO:**
```typescript
// In search.ts
[ ] Add industry_slug parameter to searchQuestions()
[ ] Add company_type parameter to searchQuestions()
[ ] Add interview_stage parameter to searchQuestions()
[ ] Join question_targets table and ORDER BY weight DESC
[ ] Return coverage_report with missing areas enumerated

// In assemble.ts
[ ] Store filter_conditions and why_selected in session output
[ ] Add explicit "insufficient_coverage" enumeration by category
```

---

## Guideline 4: Interview Structure Templates

### STATUS: WELL IMPLEMENTED

**What EXISTS:**
- `role_templates` table with role+level -> category percentages
- `templates.ts:DEFAULT_ROLE_TEMPLATES` for fallback
- `templates.ts:LEVEL_ADJUSTMENTS` for difficulty/depth expectations
- `templates.ts:COMPANY_STYLE_ADJUSTMENTS` for FAANG/startup/enterprise focus
- `assemble.ts:sequenceQuestions()` creates warmup -> core -> depth -> wrapup flow
- Section percentages: warmup (15%), core (60%), depth (20%), wrapup (5%)

**What's CORRECT:**
- Agent never improvises structure - uses deterministic template
- Templates are stored in DB and code has fallbacks
- Level adjustments modify category percentages

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| Stage-based templates | MEDIUM | No templates per interview stage (screen vs onsite) |
| Time-based pacing | LOW | Templates don't account for interview_length_minutes |
| Learned patterns integration | MEDIUM | `learned_interview_patterns` from transcripts not used |

**TODO:**
```
[ ] Add interview_stage to role_templates table
[ ] Create templates for screen vs onsite vs hiring_manager
[ ] Integrate learned_interview_patterns from transcript analysis
[ ] Scale section percentages based on interview_length_minutes
```

---

## Guideline 5: Scoring System

### STATUS: PARTIALLY IMPLEMENTED

**What EXISTS:**
- `response_scores` table with 5 dimensions: communication, relevance, depth, examples, structure
- `scoring_rubrics` table with level_1 through level_10 criteria fields
- `ResponseService.score_response()` calculates overall from dimension averages
- Dimension scores validated to 1-10 range

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| Level-anchored BARS | CRITICAL | No "acceptable for level" calibration |
| Rubric anchors not enforced | CRITICAL | LLM can score without referencing DB anchors |
| Scoring policy document | HIGH | No standardized scoring norms |
| Evidence quotes | MEDIUM | No `evidence_quotes` in response_scores |
| Missed signals tracking | MEDIUM | No `missed_signals` field |
| Red flags triggered | MEDIUM | No tracking of which rubric_red_flags triggered |
| Followup recommendation | MEDIUM | No `followup_recommendation` field |
| Deterministic scoring schema | HIGH | No JSON schema enforced for scoring output |

**What's CORRECT:**
- Dimension-based scoring (not vibes)
- Scores per response per dimension
- Highlights and improvements tracked

**TODO:**
```sql
[ ] ALTER TABLE response_scores ADD COLUMN evidence_quotes JSONB DEFAULT '[]';
[ ] ALTER TABLE response_scores ADD COLUMN missed_signals JSONB DEFAULT '[]';
[ ] ALTER TABLE response_scores ADD COLUMN red_flags_triggered JSONB DEFAULT '[]';
[ ] ALTER TABLE response_scores ADD COLUMN followup_recommendation UUID[];

[ ] Populate scoring_rubrics with anchored criteria per level:
    -- level_3 = "acceptable for junior"
    -- level_5 = "acceptable for mid"
    -- level_7 = "acceptable for senior"

[ ] Create scoring_policy document in DB or config
```

```python
# Create controlled scoring function
[ ] def score_answer(
        response_id: UUID,
        question_id: UUID,
        user_level: str,
        answer_text: str
    ) -> ScoringResult:
        # 1. Load rubric anchors from DB
        rubric = await get_rubric_for_question(question_id)
        # 2. Load expected depth for level
        depth_expectation = await get_depth_for_level(question_id, user_level)
        # 3. Score against anchors (not freeform)
        # 4. Return structured result with evidence
```

---

## Guideline 6: Adaptation / Training Plans

### STATUS: SCHEMA EXISTS, LOGIC MISSING

**What EXISTS:**
- `user_category_progress` table with average_score, trend, weakest_dimension
- `progress_history` table for daily snapshots
- `user_achievements` table for gamification

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| Gap computation logic | CRITICAL | No code to compute competency gaps |
| Practice plan generation | CRITICAL | No code to generate drill plans |
| Weak area targeting | HIGH | Next session doesn't pull from weak competencies |
| 70/20/10 rule | HIGH | No logic for 70% weak, 20% review, 10% confidence |
| Difficulty progression | MEDIUM | No gradual difficulty increase within competency |

**TODO:**
```python
[ ] Create services/adaptation_service.py:
    - compute_competency_gaps(user_id) -> list[CompetencyGap]
    - generate_practice_plan(user_id, gaps) -> PracticePlan
    - get_targeted_questions(user_id, plan_id) -> list[Question]

[ ] Add to assemble logic:
    - If user has practice_plan, use it for 70% question selection
    - Remaining 30% from template mix

[ ] Create progress aggregation job:
    - After session completion, update user_category_progress
    - Calculate trend (improving/stable/declining)
    - Identify weakest dimension per category
```

```typescript
// In assemble.ts
[ ] async function assembleTargetedInterview(
        input: UserInput,
        practicePlan?: PracticePlan
    ): Promise<AssembleResult> {
        if (practicePlan) {
            // 70% from gap competencies
            // 20% mixed review
            // 10% confidence boosters
        }
    }
```

---

## Guideline 7: End-to-End Flow

### STATUS: PARTIALLY IMPLEMENTED

**Current Flow:**
1. User form -> No profile record (MISSING)
2. Template selection -> deterministic (CORRECT)
3. Question retrieval -> hard filters (CORRECT)
4. Interview session -> structured flow (CORRECT)
5. Score answers -> dimensions tracked (PARTIAL)
6. Compute gaps -> NOT IMPLEMENTED
7. Generate practice plan -> NOT IMPLEMENTED

**What's MISSING:**

| Gap | Priority | Description |
|-----|----------|-------------|
| User intake form | HIGH | No endpoint for creating profiles |
| Profile -> template mapping | HIGH | No logic to use profile for template selection |
| Post-session gap analysis | HIGH | No automatic gap computation after session |
| Practice plan persistence | MEDIUM | Plans not saved for next session |

**TODO:**
```
[ ] POST /api/profiles - Create user profile from intake form
[ ] Add profile_id to interview_sessions
[ ] After session completion:
    - Compute scores by competency
    - Identify top 3 gaps
    - Generate practice plan
    - Save to practice_plans table
[ ] GET /api/users/{id}/practice-plan - Return current drill plan
[ ] Integration: Next session uses practice_plan for question selection
```

---

## Guideline 8: Must-Have Controls

### CHECKLIST

| Control | Status | Notes |
|---------|--------|-------|
| Applicability mapping table | SCHEMA EXISTS, NOT POPULATED | `question_targets` is empty |
| Template selection is deterministic | IMPLEMENTED | `templates.ts` + `role_templates` table |
| Hard filter enforcement in backend | IMPLEMENTED | `search.ts` enforces filters |
| Provenance tracking | NOT IMPLEMENTED | No `why_selected` stored |
| No hallucination gate | PARTIAL | TypeScript validates, API doesn't |
| Coverage checks | PARTIAL | Returns partial, doesn't enumerate missing |

**TODO:**
```
[ ] Populate question_targets for all 733 questions
[ ] Add provenance_tracking table or JSONB field to session
[ ] Add API middleware for hallucination rejection
[ ] Enumerate coverage gaps explicitly in insufficient_coverage errors
```

---

## Priority Implementation Order

### Phase 1: Critical Gaps (Must-Have for Production)

1. **Create profiles table and endpoint** - Foundation for personalization
2. **Populate question_targets** - Enables proper question selection
3. **Add API hallucination gate** - Security control
4. **Implement score_answer() with DB anchors** - Scoring accuracy
5. **Populate scoring_rubrics with level anchors** - Calibration basis

### Phase 2: Core Functionality

6. Create competencies table and mapping
7. Implement gap computation after sessions
8. Implement practice plan generation
9. Add provenance tracking to sessions
10. Add industry/company_type filtering

### Phase 3: Enhancement

11. Integrate learned_interview_patterns from transcripts
12. Add interview_stage to questions and templates
13. Create scoring policy document
14. Add example graded answers
15. Implement human override for score calibration

---

## Files to Create/Modify

### New Files Needed:
```
api/services/profile_service.py         - User profile management
api/services/adaptation_service.py      - Gap analysis and practice plans
api/routes/profile.py                   - Profile endpoints
api/routes/practice.py                  - Practice plan endpoints
api/middleware/hallucination_guard.py   - API-level validation
sql/migrations/010_profiles_schema.sql  - Profiles and practice plans
sql/seed/question_targets.sql           - Applicability data for questions
sql/seed/scoring_rubrics.sql            - Level-anchored criteria
scripts/populate_question_targets.py    - Script to map questions
```

### Files to Modify:
```
api/main.py                             - Add middleware
api/services/response_service.py        - Add DB-anchored scoring
agent/src/logic/assemble.ts             - Add practice plan integration
agent/src/retrieval/search.ts           - Add industry/company filters
```

---

## Summary Scorecard

| Guideline | Score | Notes |
|-----------|-------|-------|
| 1. LLM Isolation | 7/10 | Core implemented, API gate missing |
| 2. Database Schema | 5/10 | Schema exists, key tables missing/empty |
| 3. Retrieval | 6/10 | Filters work, weights/industry missing |
| 4. Templates | 8/10 | Well implemented |
| 5. Scoring | 4/10 | Structure exists, calibration missing |
| 6. Adaptation | 2/10 | Schema only, no logic |
| 7. E2E Flow | 5/10 | Session flow works, bookends missing |
| 8. Controls | 5/10 | Partial implementation |

**Overall: 5.25/10** - Solid foundation, significant work needed on personalization and calibration.
