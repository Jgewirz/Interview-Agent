# LLM Feeding & Control Strategy

## Overview

This document explains how the Interview Agent LLM is **fed** (given context) and **controlled** (constrained) to accomplish sector-based adaptive interviewing with high accuracy.

---

## The Core Challenge

The LLM must:
1. Generate **accurate, relevant** interview questions when database lacks coverage
2. **Evaluate responses** against rubrics without hallucinating scores
3. Stay **grounded** in sector-specific knowledge
4. **Never fabricate** facts or competencies that don't exist

---

## Feeding Strategy: What Context the LLM Receives

### 1. Sector Knowledge Base (Static Context)

Every LLM call receives sector-specific grounding:

```
┌─────────────────────────────────────────────────────────────────┐
│                    SECTOR KNOWLEDGE BASE                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Technology                    Healthcare                       │
│  ├── Core Competencies         ├── Core Competencies           │
│  │   • System Design           │   • Patient Care              │
│  │   • Algorithms              │   • Clinical Judgment         │
│  │   • Code Quality            │   • HIPAA Compliance          │
│  ├── Industry Terms            ├── Industry Terms              │
│  │   • microservices, CI/CD    │   • EMR, triage, discharge    │
│  ├── Regulations               ├── Regulations                 │
│  │   • GDPR, SOC2              │   • HIPAA, Joint Commission   │
│  └── Example Companies         └── Example Companies           │
│      • Google, Amazon              • Mayo Clinic, Kaiser       │
│                                                                 │
│  [14 SECTORS FULLY DEFINED]                                     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 2. Role & Level Context (Dynamic Context)

Each question generation includes:

```python
{
    "role": "Software Engineer",
    "responsibilities": ["Design systems", "Write code", "Review PRs"],
    "skills": ["Python", "System design", "Communication"],

    "level": "Senior",
    "years_experience": "5-8 years",
    "expected_depth": "Expert execution, system thinking",
    "decision_scope": "Cross-functional decisions",
    "leadership_expectation": "Technical leadership, team influence"
}
```

### 3. Example Questions (Few-Shot Learning)

The LLM sees 2-3 example questions from the database:

```
Example 1:
- Question: "Tell me about a time you debugged a complex production issue."
- Category: behavioral
- Difficulty: 4/5
- Competencies: [debugging, problem_solving]

Example 2:
- Question: "How would you design a rate limiter for our API?"
- Category: technical
- Difficulty: 4/5
- Competencies: [system_design]
```

### 4. Scoring Rubrics (Evaluation Context)

For response evaluation:

```
Dimension: Relevance (Weight: 1.0)
├── Score 1: Does not address question; off-topic
├── Score 3: Directly answers with appropriate focus
└── Score 5: Exceptional insight beyond the question

Positive Signals: ["specific example", "quantified impact"]
Red Flags: ["vague", "hypothetical only", "blaming others"]
```

---

## Control Strategy: How the LLM is Constrained

### 1. Hybrid DB-First Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     QUESTION GENERATION FLOW                      │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Request: "Need behavioral question for senior nurse"            │
│                          │                                       │
│                          ▼                                       │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ STEP 1: Search Database                                  │    │
│  │ SELECT * FROM questions                                  │    │
│  │ WHERE sector = 'healthcare'                              │    │
│  │   AND category = 'behavioral'                            │    │
│  │   AND difficulty BETWEEN 3 AND 5                         │    │
│  └────────────────────────────┬────────────────────────────┘    │
│                               │                                  │
│                               ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ STEP 2: Score Relevance                                  │    │
│  │                                                          │    │
│  │ Relevance Score = weighted sum of:                       │    │
│  │   • Sector match (30%)                                   │    │
│  │   • Role match (20%)                                     │    │
│  │   • Level match (15%)                                    │    │
│  │   • Category match (15%)                                 │    │
│  │   • Competency match (20%)                               │    │
│  └────────────────────────────┬────────────────────────────┘    │
│                               │                                  │
│                               ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ STEP 3: Decision Gate                                    │    │
│  │                                                          │    │
│  │ IF score >= 0.70  →  USE DATABASE QUESTION               │    │
│  │ IF score >= 0.50  →  ENHANCE WITH LLM                    │    │
│  │ IF score < 0.50   →  GENERATE SYNTHETIC                  │    │
│  └────────────────────────────┬────────────────────────────┘    │
│                               │                                  │
│                               ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ STEP 4: Synthetic Generation (if needed)                 │    │
│  │                                                          │    │
│  │ LLM receives:                                            │    │
│  │   • Full sector knowledge base                           │    │
│  │   • Role/level context                                   │    │
│  │   • Example questions (few-shot)                         │    │
│  │   • Category-specific guidelines                         │    │
│  │   • Strict output schema                                 │    │
│  └────────────────────────────┬────────────────────────────┘    │
│                               │                                  │
│                               ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ STEP 5: Validation                                       │    │
│  │                                                          │    │
│  │ ✓ Question ends with ?                                   │    │
│  │ ✓ Has ideal answer elements                              │    │
│  │ ✓ Has followup questions                                 │    │
│  │ ✓ Competencies match target                              │    │
│  │ ✓ Generation confidence >= 0.7                           │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

### 2. Structured Output Enforcement

All LLM outputs are JSON with strict schemas:

```json
{
  "question_text": "string (required, must end with ?)",
  "category": "enum: behavioral|technical|situational|general",
  "difficulty": "integer: 1-5",
  "competencies": "array of strings from allowed list",
  "ideal_answer_elements": "array, min 2 items",
  "followup_questions": "array, min 1 item",
  "scoring_rubric": "array of rubric elements",
  "generation_confidence": "float: 0.0-1.0",
  "generation_reasoning": "string explaining the generation"
}
```

### 3. Evaluation Guardrails

When scoring responses:

```
┌─────────────────────────────────────────────────────────────────┐
│                    EVALUATION GUARDRAILS                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  INPUT VALIDATION                                               │
│  ├── Response text sanitized (no HTML/scripts)                  │
│  ├── Response length capped (10,000 chars)                      │
│  └── Context verified (question exists in DB or was generated)  │
│                                                                 │
│  OUTPUT VALIDATION                                              │
│  ├── Scores must be integers 1-5 (no 3.5, no 6)                │
│  ├── Evidence quotes must appear in actual response             │
│  ├── All required dimensions must be scored                     │
│  ├── Competency signals limited to expected competencies        │
│  └── Confidence scores validated (0.0-1.0)                      │
│                                                                 │
│  RETRY LOGIC                                                    │
│  ├── On validation failure, retry with error feedback           │
│  ├── Max 2 retries                                              │
│  └── Return validation errors if all retries fail               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 4. Evidence Verification

```python
def validate_evidence_quotes(scores, response_text):
    """Ensure LLM didn't hallucinate quotes."""
    for score in scores:
        for quote in score.evidence_quotes:
            # Quote must actually appear in the response
            if quote.lower() not in response_text.lower():
                raise ValidationError(f"Quote not found: '{quote}'")
```

---

## The Complete System Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           COMPLETE INTERVIEW FLOW                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  USER INTERACTION                                                           │
│  ════════════════                                                           │
│                                                                             │
│  1. User logs in                                                            │
│     └── Select: Healthcare (sector)                                         │
│                                                                             │
│  2. User selects role                                                       │
│     └── Select: Registered Nurse (role)                                     │
│     └── Select: Senior (level)                                              │
│                                                                             │
│  ════════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  SYSTEM: GENERATE INTERVIEW                                                 │
│  ══════════════════════════                                                 │
│                                                                             │
│  3. Load sector context                                                     │
│     └── Healthcare competencies: patient_care, clinical_judgment, etc.     │
│     └── Industry terms: EMR, triage, discharge, etc.                        │
│     └── Regulations: HIPAA, Joint Commission, etc.                          │
│                                                                             │
│  4. Get user progress                                                       │
│     └── Weak competencies: [crisis_response, documentation]                 │
│     └── Mastered: [patient_care, hipaa_compliance]                         │
│                                                                             │
│  5. Generate adaptive session (12 questions)                                │
│     ├── 40% focus on weak areas (crisis_response, documentation)           │
│     ├── 60% balanced coverage                                               │
│     └── For each question slot:                                             │
│         ├── Search DB → score relevance                                     │
│         ├── If relevant (≥0.7): use DB question                            │
│         ├── If partial (0.5-0.7): enhance with LLM                         │
│         └── If insufficient (<0.5): generate synthetic                      │
│                                                                             │
│  ════════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  USER: ANSWER QUESTIONS                                                     │
│  ══════════════════════                                                     │
│                                                                             │
│  6. Present questions in order:                                             │
│     ├── Warmup (1-2): Easy general questions                               │
│     ├── Core (6-7): Mix of technical, behavioral, situational              │
│     ├── Depth (2-3): Harder questions with followups                       │
│     └── Wrapup (1-2): Reflection, candidate questions                      │
│                                                                             │
│  7. User responds (text or audio transcription)                             │
│                                                                             │
│  ════════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  SYSTEM: EVALUATE RESPONSES                                                 │
│  ══════════════════════════                                                 │
│                                                                             │
│  8. For each response, LLM evaluates:                                       │
│     ├── INPUT:                                                              │
│     │   • Question (from DB or synthetic)                                   │
│     │   • User's response text                                              │
│     │   • Scoring rubric (BARS anchors)                                     │
│     │   • Expected competencies                                             │
│     │                                                                       │
│     ├── LLM SCORES:                                                         │
│     │   • Relevance: 4/5                                                    │
│     │   • Structure: 3/5                                                    │
│     │   • Depth: 4/5                                                        │
│     │   • Examples: 5/5                                                     │
│     │   • Communication: 4/5                                                │
│     │                                                                       │
│     └── OUTPUT VALIDATED:                                                   │
│         ✓ Scores in range 1-5                                              │
│         ✓ Evidence quotes exist in response                                │
│         ✓ All dimensions scored                                            │
│                                                                             │
│  ════════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  SYSTEM: UPDATE PROGRESS                                                    │
│  ═══════════════════════                                                    │
│                                                                             │
│  9. Aggregate scores:                                                       │
│     ├── Overall session score: 3.8/5 (meets_bar)                           │
│     ├── Competency scores:                                                  │
│     │   • crisis_response: 3.2 (improved from 2.8)                         │
│     │   • documentation: 3.5 (improved from 3.0)                           │
│     └── Dimension scores:                                                   │
│         • Structure: 3.2 (weak - needs work)                               │
│                                                                             │
│  10. Check mastery:                                                         │
│      ├── crisis_response: 3.2 (need 4.0 for 3 sessions)                    │
│      └── documentation: 3.5 (need 4.0 for 3 sessions)                      │
│                                                                             │
│  ════════════════════════════════════════════════════════════════════════   │
│                                                                             │
│  ADAPTIVE LOOP                                                              │
│  ═════════════                                                              │
│                                                                             │
│  11. Since not all competencies mastered:                                   │
│      └── Generate next session focusing on:                                 │
│          • crisis_response (50% more weight)                               │
│          • documentation (30% more weight)                                  │
│          • structure dimension practice                                     │
│                                                                             │
│  12. Repeat until:                                                          │
│      ├── All competencies ≥ 4.0 for 3 consecutive sessions                │
│      ├── User achieves "competency_achieved" status                        │
│      └── Or max 10 iterations (continue practicing)                        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## What Makes This Approach Accurate

### 1. Grounding in Domain Knowledge

The LLM isn't guessing - it has explicit knowledge of:
- **14 sectors** with competencies, terms, regulations
- **8 levels** with clear expectations
- **Existing questions** as style examples
- **Scoring rubrics** with concrete anchors

### 2. Database-First Philosophy

- Questions from DB are **always preferred**
- Synthetic generation only when **necessary**
- Generated questions can be **saved back** to DB for reuse

### 3. Multi-Layer Validation

```
Input Validation → LLM Generation → Output Validation → Business Rules
```

### 4. Confidence Tracking

- Every synthetic question has `generation_confidence` score
- Low-confidence questions can be flagged for human review
- High-quality synthetics can be promoted to DB

### 5. Evidence-Based Evaluation

- Scores must cite **actual quotes** from responses
- Validation layer **verifies** quotes exist
- Prevents hallucinated assessments

---

## Configuration Options

```python
# Relevance thresholds
RELEVANCE_THRESHOLD = 0.7    # Use DB question if >= this
ENHANCEMENT_THRESHOLD = 0.5  # Enhance existing if >= this

# Quality thresholds
MIN_GENERATION_CONFIDENCE = 0.7  # Reject below this
SAVE_TO_DB_THRESHOLD = 0.85      # Only save high-quality synthetics

# Mastery thresholds
MASTERY_SCORE = 4.0              # Score needed for mastery
CONSECUTIVE_REQUIRED = 3         # Sessions at threshold needed
MAX_ITERATIONS = 10              # Prevent infinite loops

# LLM settings
GENERATION_TEMPERATURE = 0.7     # Higher = more creative
EVALUATION_TEMPERATURE = 0.3     # Lower = more consistent
```

---

## Key Files

| File | Purpose |
|------|---------|
| `synthetic_generator.py` | Hybrid question generation with DB-first, synthetic fallback |
| `llm_evaluator.py` | Response evaluation with validation |
| `adaptive_engine.py` | Adaptive learning loop |
| `SectorKnowledgeBase` | Static sector/level context |

---

## Summary

The LLM is **fed**:
1. Rich sector context (competencies, terms, regulations)
2. Role and level expectations
3. Example questions from database
4. Scoring rubrics with concrete anchors

The LLM is **controlled**:
1. Database-first architecture minimizes synthetic generation
2. Strict output schemas with validation
3. Evidence verification prevents hallucinated scores
4. Confidence tracking flags uncertain outputs
5. Retry logic handles validation failures

This creates an interview agent that is both **flexible** (can handle any sector/role) and **accurate** (grounded in structured knowledge, validated outputs).
