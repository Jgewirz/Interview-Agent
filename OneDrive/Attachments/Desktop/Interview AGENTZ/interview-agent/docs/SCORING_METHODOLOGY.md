# Enhanced Scoring Methodology

## Overview

The Interview Agent uses a **rubric-driven, evidence-based scoring system** that evaluates candidate responses like a real interviewer would. Every score is backed by evidence from the answer and anchored to stored BARS (Behaviorally Anchored Rating Scale) criteria.

## Key Principles

1. **No Hallucinations**: Every score must be backed by exact quotes from the answer
2. **Rubric-Anchored**: Scores use stored BARS anchors, not "vibes"
3. **Level-Calibrated**: Expectations scale with experience level (junior vs senior)
4. **Consistent & Repeatable**: Same input + same rubric = same output
5. **Auditable**: Full evidence trail for every dimension score

## Scoring Scale

All dimensions use a **1-5 scale**:

| Score | Meaning | Description |
|-------|---------|-------------|
| 1 | Missing Fundamentals | Does not demonstrate the dimension at all |
| 2 | Below Expectations | Partial demonstration with significant gaps |
| 3 | Meets Level | Appropriate for the expected experience level |
| 4 | Above Expectations | Strong demonstration, exceeds expectations |
| 5 | Exceptional | Outstanding, could teach others |

## Scoring Dimensions

### Universal Dimensions (All Question Types)
- **Relevance**: Does the answer address the question asked?
- **Communication**: Clarity, articulation, professional language
- **Depth for Level**: Appropriate detail for experience level

### Behavioral Questions
- **Structure**: STAR framework usage (Situation, Task, Action, Result)
- **Ownership**: Taking responsibility, "I did" vs "we did"
- **Impact**: Quantified outcomes and measurable results

### Technical Questions
- **Correctness**: Technical accuracy and factual precision
- **Reasoning & Tradeoffs**: Quality of analysis, alternatives considered

### Situational Questions
- **Structure**: Logical flow and organization
- **Reasoning & Tradeoffs**: Problem-solving approach
- **Impact**: Projected outcomes

## Scoring Architecture

### Layer 1: Deterministic Checks (Fast, Consistent)

Rule-based analysis that runs before LLM evaluation:

```python
# What deterministic scoring detects:
- STAR structure presence (behavioral)
- Quantified metrics (15%, $1M, 3x)
- Tradeoff language ("on the other hand", "pros and cons")
- Edge case discussion (technical)
- Filler words (um, like, you know)
- Blame patterns ("wasn't my fault")
- Keyword relevance to question
```

### Layer 2: LLM Rubric Evaluation (Evidence Extraction)

GPT-4o scores against BARS anchors and extracts evidence:

```json
{
  "dimensions": [
    {
      "dimension": "relevance",
      "score": 4,
      "confidence": 0.85,
      "evidence_quotes": ["I led the migration project"],
      "missed_signals": [],
      "feedback": "Directly addressed the question"
    }
  ],
  "red_flags_triggered": [],
  "overall_summary": "Strong response with clear ownership"
}
```

### Layer 3: Score Combination

Deterministic and LLM scores are combined based on confidence:

```python
combined_score = (det_score * det_confidence + llm_score * llm_confidence) / total_confidence
```

## BARS Anchors

Each dimension has stored anchor descriptions for each score level:

```sql
-- Example: Relevance dimension
score_1_anchor: "Does not address the question; completely off-topic"
score_3_anchor: "Directly answers the question with appropriate focus"
score_5_anchor: "Exceptionally targeted response that reframes question insight"

-- Signal phrases to detect
score_3_signals: ["answered", "addressed", "responded to", "covered"]
score_5_signals: ["anticipated", "proactively", "additionally", "beyond the question"]
```

## Output Format

### Per-Answer Output

```json
{
  "question_id": "uuid",
  "role_slug": "software_eng",
  "level_slug": "senior",
  "question_type": "behavioral",

  "scores": {
    "relevance": 4,
    "structure": 3,
    "depth_for_level": 4,
    "ownership": 4,
    "impact": 3
  },

  "dimension_confidence": {
    "relevance": 0.85,
    "structure": 0.78
  },

  "evidence_quotes": {
    "ownership": ["I led the initiative", "my decision was"],
    "impact": ["improved by 40%"]
  },

  "missed_signals": {
    "impact": ["No broader organizational impact mentioned"]
  },

  "red_flags_triggered": [],

  "overall_score": 3.6,
  "overall_summary": "Strong behavioral response with good ownership...",

  "followup_recommendations": [
    {"type": "ask_followup", "target_slug": "impact", "reason": "Missing metrics"}
  ]
}
```

### Per-Session Output

```json
{
  "session_id": "uuid",

  "competency_totals": [
    {"competency_slug": "leadership", "avg_score": 4.2, "question_count": 3},
    {"competency_slug": "problem_solving", "avg_score": 3.5, "question_count": 4}
  ],

  "dimension_aggregates": {
    "relevance": {"avg_score": 4.0, "min_score": 3, "max_score": 5},
    "structure": {"avg_score": 3.5, "min_score": 2, "max_score": 4}
  },

  "top_strengths": [
    {"category": "dimension", "slug": "relevance", "avg_score": 4.0}
  ],

  "top_gaps": [
    {"category": "dimension", "slug": "impact", "avg_score": 2.5}
  ],

  "overall_score": 3.4,
  "overall_band": "meets_bar",

  "practice_plan": [
    {
      "focus_area": "impact",
      "priority": 1,
      "reason": "Low score (2.5/5) - practice quantifying outcomes",
      "recommended_question_ids": ["uuid1", "uuid2"],
      "difficulty_range": [2, 4]
    }
  ]
}
```

## API Endpoints

### Score an Answer

```http
POST /api/scoring/answer
{
  "session_id": "uuid",
  "question_id": "uuid",
  "answer_text": "My response...",
  "use_llm": true,
  "include_followups": true
}
```

### Get Session Score

```http
GET /api/scoring/session/{session_id}?include_practice_plan=true
```

### Get Practice Plan

```http
GET /api/scoring/session/{session_id}/practice-plan
```

### Get BARS Anchors

```http
GET /api/scoring/dimensions/{dimension_slug}/anchors?level_slug=senior
```

## Adding New Rubrics

### 1. Add BARS Anchors

```sql
INSERT INTO bars_anchors (
  dimension_slug, level_slug, role_slug,
  score_1_anchor, score_2_anchor, score_3_anchor, score_4_anchor, score_5_anchor,
  score_1_signals, score_3_signals, score_5_signals
) VALUES (
  'new_dimension', 'senior', 'software_eng',
  'Level 1 description...',
  'Level 2 description...',
  'Level 3 description...',
  'Level 4 description...',
  'Level 5 description...',
  '["signal1", "signal2"]',
  '["signal3", "signal4"]',
  '["signal5", "signal6"]'
);
```

### 2. Add Competency Rubrics

```sql
INSERT INTO competency_rubrics (
  competency_slug, dimension_slug, level_slug,
  must_have_signals, nice_to_have_signals, red_flag_signals,
  min_signals_for_3, min_signals_for_5
) VALUES (
  'leadership', 'ownership', 'senior',
  '["led", "drove", "initiated"]',
  '["mentored", "coached"]',
  '["delegated everything", "blamed team"]',
  2, 4
);
```

## Testing

Run scoring tests:

```bash
cd interview-agent
pytest tests/test_scoring.py -v
```

Key test categories:
- Evidence validation (quotes must exist in answer)
- Deterministic scoring (STAR detection, metrics, filler words)
- Score calculation (weighted averages, bands)
- Output model validation (score ranges, required fields)

## Database Schema

### Core Tables

- `scoring_dimensions`: Dimension definitions with weights
- `bars_anchors`: BARS anchors per dimension/level/role
- `competency_rubrics`: Competency-specific rubrics
- `response_scores`: Per-response dimension scores with evidence
- `session_aggregations`: Session-level aggregated scores
- `practice_recommendations`: Generated practice plans
- `rubric_versions`: Rubric snapshots for auditability

### Key Functions

```sql
-- Get BARS anchors with fallback
SELECT * FROM get_bars_anchors('relevance', 'senior', 'software_eng');

-- Get dimension weights for question type
SELECT * FROM get_dimension_weights('behavioral');
```

## Calibration

### Gold Scores

Store "gold standard" scores for calibration:

```sql
-- Compare model scores vs gold
SELECT
  response_id,
  dimension,
  model_score,
  gold_score,
  ABS(model_score - gold_score) as drift
FROM scoring_calibration
WHERE drift > 1;  -- Flag significant drift
```

### Threshold Tuning

Adjust deterministic thresholds based on validation:

```python
# In deterministic_scorer.py
FILLER_THRESHOLD = 0.05  # 5% of words
KEYWORD_COVERAGE_THRESHOLD = 0.4  # 40% coverage for "relevant"
```
