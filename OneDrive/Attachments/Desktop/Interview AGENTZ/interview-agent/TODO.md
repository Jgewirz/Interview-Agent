# Interview Agent - Implementation TODO

## Phase 1: Critical Gaps (Must-Have)

### Database
- [ ] Create `profiles` table for user intake form
- [ ] Create `industries` and `company_types` normalized tables
- [ ] Create `competencies` table for structured tracking
- [ ] Create `practice_plans` table for drill plans
- [ ] Add `interview_stage` column to `questions`
- [ ] Populate `question_targets` for all 733 questions
- [ ] Populate `scoring_rubrics` with level-anchored criteria (1/3/5/7/10)

### API Layer
- [ ] Add hallucination guard middleware to `api/main.py`
- [ ] Create `POST /api/profiles` endpoint
- [ ] Create `GET /api/users/{id}/practice-plan` endpoint
- [ ] Implement `score_answer()` that enforces DB rubric anchors

### Services
- [ ] Create `api/services/profile_service.py`
- [ ] Create `api/services/adaptation_service.py` with:
  - `compute_competency_gaps(user_id)`
  - `generate_practice_plan(user_id, gaps)`
  - `get_targeted_questions(user_id, plan_id)`

---

## Phase 2: Core Functionality

### Retrieval Enhancements
- [ ] Add `industry_slug` filter to `searchQuestions()`
- [ ] Add `company_type` filter to `searchQuestions()`
- [ ] Add `interview_stage` filter to `searchQuestions()`
- [ ] Join `question_targets` and ORDER BY weight
- [ ] Store `why_selected` provenance in session output

### Scoring Improvements
- [ ] Add `evidence_quotes` field to `response_scores`
- [ ] Add `missed_signals` field to `response_scores`
- [ ] Add `red_flags_triggered` field to `response_scores`
- [ ] Add `followup_recommendation` field to `response_scores`
- [ ] Create scoring policy document

### Adaptation Logic
- [ ] Implement gap computation after session completion
- [ ] Implement 70/20/10 question selection rule
- [ ] Implement difficulty progression within competency band
- [ ] Add `profile_id` to `interview_sessions`

---

## Phase 3: Enhancement

- [ ] Integrate `learned_interview_patterns` from transcript analysis
- [ ] Add interview_stage to `role_templates`
- [ ] Add example graded answers to `ideal_answers` table
- [ ] Implement human override for score calibration
- [ ] Create stage-based templates (screen/onsite/bar_raiser)
- [ ] Scale section percentages based on `interview_length_minutes`

---

## New Files to Create

```
api/middleware/hallucination_guard.py
api/services/profile_service.py
api/services/adaptation_service.py
api/routes/profile.py
api/routes/practice.py
sql/migrations/010_profiles_schema.sql
sql/seed/question_targets.sql
sql/seed/scoring_rubrics.sql
scripts/populate_question_targets.py
```

---

## Current Status

| Component | Status |
|-----------|--------|
| LLM Isolation | 7/10 - Core works, API gate needed |
| DB Schema | 5/10 - Base exists, key tables missing |
| Retrieval | 6/10 - Filters work, weights/industry missing |
| Templates | 8/10 - Well implemented |
| Scoring | 4/10 - Structure exists, calibration missing |
| Adaptation | 2/10 - Schema only, no logic |
| E2E Flow | 5/10 - Session works, personalization missing |

**Overall: 5.25/10**
