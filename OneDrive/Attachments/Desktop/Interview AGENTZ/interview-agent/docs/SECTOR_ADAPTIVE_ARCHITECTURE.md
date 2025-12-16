# Sector-Based Adaptive Interview Agent Architecture

## Executive Summary

This document outlines the architecture for extending the interview agent to support:
1. **14 Industry Sectors** with role/level hierarchies
2. **Adaptive Learning Loop** that identifies weaknesses and regenerates targeted interviews
3. **LLM Isolation Strategy** to prevent hallucination while enabling intelligent evaluation

---

## 1. User Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER JOURNEY                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  1. LOGIN                                                                   │
│     └── User authenticates                                                  │
│                                                                             │
│  2. SELECT SECTOR                                                           │
│     └── Choose from 14 sectors (Technology, Healthcare, Finance, etc.)     │
│                                                                             │
│  3. SELECT ROLE + LEVEL                                                     │
│     └── Roles filtered by sector                                           │
│     └── Levels: intern → junior → mid → senior → staff → director          │
│                                                                             │
│  4. TAKE INTERVIEW                                                          │
│     └── Agent loads sector/role/level-specific script                      │
│     └── Warmup → Core → Depth → Wrapup structure                           │
│     └── User responds via text/audio                                        │
│                                                                             │
│  5. RECEIVE EVALUATION                                                      │
│     └── LLM scores each response against rubrics                           │
│     └── Dimension scores: relevance, structure, depth, correctness, etc.   │
│     └── Competency scores aggregated                                        │
│     └── Overall band: needs_work → developing → meets_bar → exceptional    │
│                                                                             │
│  6. IDENTIFY WEAK AREAS                                                     │
│     └── System identifies bottom 3 competencies                            │
│     └── System identifies bottom 3 dimensions                              │
│     └── Generates improvement recommendations                               │
│                                                                             │
│  7. ADAPTIVE PRACTICE (LOOP)                                                │
│     └── Generate new interview targeting weak areas                        │
│     └── Increase question weight for weak competencies                     │
│     └── Repeat until competency threshold met (e.g., score ≥ 4.0)          │
│                                                                             │
│  8. COMPETENCY ACHIEVED                                                     │
│     └── User graduates when all competencies ≥ threshold                   │
│     └── Unlock next level or cross-train in adjacent sector                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Sector Hierarchy

### 14 Industry Sectors

| Sector | Common Roles | Unique Competencies |
|--------|--------------|---------------------|
| **Technology** | Software Engineer, Data Scientist, DevOps, PM | system_design, algorithms, scalability |
| **Healthcare** | Nurse, Physician, Admin, Lab Tech | patient_care, hipaa_compliance, clinical_judgment |
| **Finance** | Analyst, Accountant, Trader, Compliance | financial_modeling, risk_assessment, regulatory |
| **Government** | Policy Analyst, Administrator, Inspector | public_service, compliance, bureaucratic_navigation |
| **Legal** | Attorney, Paralegal, Compliance Officer | legal_research, case_analysis, ethics |
| **Education** | Teacher, Administrator, Counselor | pedagogy, curriculum_design, student_engagement |
| **Retail** | Store Manager, Buyer, Merchandiser | customer_service, inventory_mgmt, sales |
| **Real Estate** | Agent, Property Manager, Appraiser | negotiation, market_analysis, client_relations |
| **Hospitality** | Hotel Manager, Chef, Event Coordinator | guest_experience, operations, crisis_mgmt |
| **Manufacturing** | Production Manager, QA, Engineer | process_optimization, safety, lean_manufacturing |
| **Construction** | Project Manager, Estimator, Safety Officer | project_planning, site_safety, regulatory |
| **Logistics** | Supply Chain Manager, Dispatcher, Analyst | logistics_optimization, vendor_mgmt, forecasting |
| **Media** | Producer, Editor, Marketing, Content | creative_direction, audience_engagement, deadlines |
| **Nonprofit** | Program Director, Fundraiser, Volunteer Coord | mission_alignment, donor_relations, impact_measurement |

### Level Progression (Universal)

```
intern (0-1 yr)     → Focus: learning fundamentals, following instructions
junior (1-2 yr)     → Focus: executing defined tasks, growing skills
mid (2-5 yr)        → Focus: owning projects, mentoring juniors
senior (5-8 yr)     → Focus: system thinking, cross-functional leadership
staff (8-12 yr)     → Focus: org-wide impact, technical strategy
principal (12+ yr)  → Focus: company-wide influence, external thought leadership
manager (varies)    → Focus: people leadership, team performance
director (varies)   → Focus: department strategy, executive collaboration
```

---

## 3. Database Schema Extensions

### New Tables

```sql
-- Migration 013: Sectors
CREATE TABLE sectors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    icon VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Seed 14 sectors
INSERT INTO sectors (slug, name) VALUES
    ('technology', 'Technology'),
    ('healthcare', 'Healthcare'),
    ('finance', 'Finance'),
    ('government', 'Government'),
    ('legal', 'Legal'),
    ('education', 'Education'),
    ('retail', 'Retail'),
    ('real_estate', 'Real Estate'),
    ('hospitality', 'Hospitality'),
    ('manufacturing', 'Manufacturing'),
    ('construction', 'Construction'),
    ('logistics', 'Logistics'),
    ('media', 'Media'),
    ('nonprofit', 'Nonprofit');

-- Link job_roles to sectors
ALTER TABLE job_roles ADD COLUMN sector_id UUID REFERENCES sectors(id);

-- Sector-specific competencies
CREATE TABLE sector_competencies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sector_id UUID NOT NULL REFERENCES sectors(id),
    competency_slug VARCHAR(100) NOT NULL,
    competency_name VARCHAR(200) NOT NULL,
    description TEXT,
    importance_weight DECIMAL(3,2) DEFAULT 1.0, -- 0.5 to 2.0
    is_core BOOLEAN DEFAULT FALSE, -- Must-have for sector
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(sector_id, competency_slug)
);

-- Sector-specific templates (overrides role_templates)
CREATE TABLE sector_role_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sector_id UUID NOT NULL REFERENCES sectors(id),
    role_id UUID NOT NULL REFERENCES job_roles(id),
    level_id UUID NOT NULL REFERENCES levels(id),
    behavioral_pct INTEGER NOT NULL CHECK (behavioral_pct BETWEEN 0 AND 100),
    technical_pct INTEGER NOT NULL CHECK (technical_pct BETWEEN 0 AND 100),
    situational_pct INTEGER NOT NULL CHECK (situational_pct BETWEEN 0 AND 100),
    general_pct INTEGER NOT NULL CHECK (general_pct BETWEEN 0 AND 100),
    sector_competency_focus JSONB, -- ["compliance", "client_relations"]
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(sector_id, role_id, level_id),
    CHECK (behavioral_pct + technical_pct + situational_pct + general_pct = 100)
);

-- Sector-specific questions
ALTER TABLE questions ADD COLUMN sector_id UUID REFERENCES sectors(id);
CREATE INDEX idx_questions_sector ON questions(sector_id) WHERE sector_id IS NOT NULL;
```

### User Progress Extensions

```sql
-- Track competency mastery per user/sector/role
CREATE TABLE user_competency_mastery (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    sector_id UUID NOT NULL REFERENCES sectors(id),
    role_id UUID NOT NULL REFERENCES job_roles(id),
    level_id UUID NOT NULL REFERENCES levels(id),
    competency_slug VARCHAR(100) NOT NULL,
    current_score DECIMAL(3,2), -- Rolling average (last 5 sessions)
    attempts INTEGER DEFAULT 0,
    is_mastered BOOLEAN DEFAULT FALSE, -- Score ≥ 4.0 for 3 consecutive
    mastered_at TIMESTAMPTZ,
    last_practiced_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(user_id, sector_id, role_id, level_id, competency_slug)
);

-- Adaptive session targeting
CREATE TABLE adaptive_session_config (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    sector_id UUID NOT NULL REFERENCES sectors(id),
    role_id UUID NOT NULL REFERENCES job_roles(id),
    level_id UUID NOT NULL REFERENCES levels(id),
    weak_competencies JSONB NOT NULL, -- ["compliance", "communication"]
    weak_dimensions JSONB NOT NULL, -- ["depth", "structure"]
    question_weight_overrides JSONB, -- {"compliance": 2.0, "communication": 1.5}
    difficulty_adjustment INTEGER DEFAULT 0, -- -1, 0, +1
    sessions_until_reassess INTEGER DEFAULT 3,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Competency threshold configuration
CREATE TABLE competency_thresholds (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sector_id UUID REFERENCES sectors(id), -- NULL = global
    level_id UUID REFERENCES levels(id), -- NULL = all levels
    competency_slug VARCHAR(100),
    mastery_threshold DECIMAL(3,2) DEFAULT 4.0, -- Score needed
    consecutive_required INTEGER DEFAULT 3, -- Sessions at threshold
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 4. LLM Isolation Architecture

### Core Principle: LLM Evaluates, Database Generates

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        LLM ISOLATION BOUNDARY                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  DATABASE LAYER (No LLM)                                                    │
│  ├── Question generation: SELECT from questions table                       │
│  ├── Session assembly: Deterministic algorithm                              │
│  ├── Rubric retrieval: SELECT from bars_anchors, scoring_rubrics           │
│  └── Progress tracking: Pure SQL aggregations                               │
│                                                                             │
│  ─────────────────────────────────────────────────────────────────────────  │
│                                                                             │
│  LLM LAYER (Isolated, Structured Input/Output)                              │
│  ├── Response evaluation: Score user answers against rubrics               │
│  ├── Feedback generation: Explain scores with evidence                     │
│  └── Improvement suggestions: Based on detected gaps                        │
│                                                                             │
│  ─────────────────────────────────────────────────────────────────────────  │
│                                                                             │
│  VALIDATION LAYER (Post-LLM)                                                │
│  ├── Score range validation: 1-5 only                                       │
│  ├── Evidence verification: Quotes must exist in response                   │
│  └── Hallucination detection: No invented facts                             │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### LLM Input Structure (What We Feed)

```typescript
interface EvaluationInput {
  // Context (immutable, from database)
  context: {
    sector: string;           // "Technology"
    role: string;             // "Software Engineer"
    level: string;            // "Senior"
    question_id: string;      // UUID
    question_text: string;    // The actual question
    question_category: string; // "behavioral" | "technical" | "situational" | "general"
    expected_competencies: string[]; // ["system_design", "leadership"]
  };

  // Rubric (from bars_anchors table)
  rubric: {
    dimensions: {
      dimension_slug: string;  // "relevance"
      weight: number;          // 1.0
      anchors: {
        score_1: string;       // "Does not address question"
        score_3: string;       // "Directly answers question"
        score_5: string;       // "Exceptional insight"
      };
      signals: {
        positive: string[];    // ["specific example", "quantified impact"]
        negative: string[];    // ["vague", "off-topic", "no example"]
      };
    }[];
  };

  // Candidate response (user input)
  response: {
    text: string;              // User's answer
    duration_seconds?: number; // How long they took
  };
}
```

### LLM Output Structure (What We Expect)

```typescript
interface EvaluationOutput {
  scores: {
    dimension_slug: string;    // "relevance"
    score: number;             // 1-5 (enforced)
    confidence: number;        // 0.0-1.0
    evidence_quotes: string[]; // Direct quotes from response
    reasoning: string;         // Why this score (2-3 sentences)
  }[];

  competency_signals: {
    competency_slug: string;   // "leadership"
    detected: boolean;
    evidence?: string;         // Quote if detected
  }[];

  feedback: {
    strengths: string[];       // Max 3
    improvements: string[];    // Max 3
  };

  // Computed by system, not LLM
  overall_score?: number;      // Weighted average
  overall_band?: string;       // Computed from score
}
```

### LLM Prompt Template

```markdown
# Interview Response Evaluation

You are an expert interviewer evaluating a candidate's response.

## Context
- **Sector**: {{sector}}
- **Role**: {{role}} ({{level}} level)
- **Question Category**: {{question_category}}
- **Expected Competencies**: {{expected_competencies}}

## Question
{{question_text}}

## Candidate Response
{{response_text}}

## Scoring Rubric
Evaluate the response on these dimensions:

{{#each dimensions}}
### {{dimension_name}} (Weight: {{weight}})
- **1 (Poor)**: {{anchor_1}}
- **3 (Acceptable)**: {{anchor_3}}
- **5 (Exceptional)**: {{anchor_5}}

**Positive Signals**: {{positive_signals}}
**Red Flags**: {{negative_signals}}
{{/each}}

## Instructions
1. Score each dimension from 1-5 (integers only)
2. Provide 1-2 direct quotes from the response as evidence
3. Explain your reasoning in 2-3 sentences
4. Identify which expected competencies were demonstrated
5. List 2-3 specific strengths and 2-3 specific improvements

## Output Format
Respond in JSON matching this schema:
```json
{
  "scores": [...],
  "competency_signals": [...],
  "feedback": {...}
}
```

**IMPORTANT**:
- Only quote text that appears in the candidate's response
- Do not invent or assume facts not stated
- Score based solely on what was said, not what might be implied
```

### Validation Rules (Post-LLM)

```typescript
function validateEvaluation(input: EvaluationInput, output: EvaluationOutput): ValidationResult {
  const errors: string[] = [];

  // 1. Score range validation
  for (const score of output.scores) {
    if (score.score < 1 || score.score > 5 || !Number.isInteger(score.score)) {
      errors.push(`Invalid score ${score.score} for ${score.dimension_slug}`);
    }
  }

  // 2. Evidence verification - quotes must exist in response
  for (const score of output.scores) {
    for (const quote of score.evidence_quotes) {
      if (!input.response.text.toLowerCase().includes(quote.toLowerCase().trim())) {
        errors.push(`Evidence quote not found in response: "${quote}"`);
      }
    }
  }

  // 3. Dimension coverage - all required dimensions scored
  const requiredDimensions = input.rubric.dimensions.map(d => d.dimension_slug);
  const scoredDimensions = output.scores.map(s => s.dimension_slug);
  const missing = requiredDimensions.filter(d => !scoredDimensions.includes(d));
  if (missing.length > 0) {
    errors.push(`Missing scores for dimensions: ${missing.join(', ')}`);
  }

  // 4. Competency validation - only expected competencies
  const expectedCompetencies = new Set(input.context.expected_competencies);
  for (const signal of output.competency_signals) {
    if (!expectedCompetencies.has(signal.competency_slug)) {
      errors.push(`Unexpected competency: ${signal.competency_slug}`);
    }
  }

  return { valid: errors.length === 0, errors };
}
```

---

## 5. Adaptive Learning Loop

### Algorithm

```python
class AdaptiveLearningLoop:
    MASTERY_THRESHOLD = 4.0  # Score needed
    CONSECUTIVE_REQUIRED = 3  # Sessions at threshold
    MAX_ITERATIONS = 10       # Prevent infinite loops

    def run(self, user_id: str, sector: str, role: str, level: str):
        iteration = 0

        while iteration < self.MAX_ITERATIONS:
            iteration += 1

            # 1. Assess current state
            mastery = self.get_competency_mastery(user_id, sector, role, level)
            unmastered = [c for c in mastery if not c.is_mastered]

            if len(unmastered) == 0:
                return {"status": "competency_achieved", "iterations": iteration}

            # 2. Identify weakest areas
            sorted_by_score = sorted(unmastered, key=lambda c: c.current_score or 0)
            focus_competencies = [c.competency_slug for c in sorted_by_score[:3]]

            # 3. Generate targeted interview
            session = self.generate_adaptive_session(
                user_id=user_id,
                sector=sector,
                role=role,
                level=level,
                focus_competencies=focus_competencies,
                weight_boost=1.5  # 50% more questions on weak areas
            )

            # 4. Conduct interview (user responds)
            responses = yield session  # Async: wait for user

            # 5. Evaluate responses (LLM)
            evaluation = self.evaluate_session(session, responses)

            # 6. Update mastery scores
            self.update_mastery(user_id, sector, role, level, evaluation)

            # 7. Check for newly mastered competencies
            newly_mastered = self.check_mastery_progress(user_id, sector, role, level)

            yield {
                "iteration": iteration,
                "evaluation": evaluation,
                "newly_mastered": newly_mastered,
                "remaining": len(unmastered) - len(newly_mastered)
            }

        return {"status": "max_iterations_reached", "iterations": iteration}

    def generate_adaptive_session(self, user_id, sector, role, level, focus_competencies, weight_boost):
        """
        Generate interview with weighted focus on weak competencies.
        """
        # Get base template
        template = self.get_sector_role_template(sector, role, level)

        # Calculate question counts
        total_questions = 12

        # Allocate extra questions to weak competencies
        focused_count = int(total_questions * 0.4)  # 40% on weak areas
        balanced_count = total_questions - focused_count

        questions = []

        # Get focused questions (weak competencies)
        for competency in focus_competencies:
            q = self.search_questions(
                sector=sector,
                role=role,
                level=level,
                competency=competency,
                limit=focused_count // len(focus_competencies),
                exclude_ids=[q.id for q in questions]
            )
            questions.extend(q)

        # Fill remaining with balanced selection
        q = self.search_questions(
            sector=sector,
            role=role,
            level=level,
            template=template,
            limit=balanced_count,
            exclude_ids=[q.id for q in questions]
        )
        questions.extend(q)

        # Sequence into interview flow
        return self.sequence_questions(questions, total_questions)

    def update_mastery(self, user_id, sector, role, level, evaluation):
        """
        Update rolling average and check mastery thresholds.
        """
        for competency_score in evaluation.competency_scores:
            slug = competency_score.competency_slug
            score = competency_score.score

            # Get or create mastery record
            mastery = self.get_or_create_mastery(user_id, sector, role, level, slug)

            # Update rolling average (last 5 sessions)
            mastery.scores_history.append(score)
            if len(mastery.scores_history) > 5:
                mastery.scores_history.pop(0)

            mastery.current_score = sum(mastery.scores_history) / len(mastery.scores_history)
            mastery.attempts += 1
            mastery.last_practiced_at = now()

            # Check for mastery
            if (mastery.current_score >= self.MASTERY_THRESHOLD and
                len(mastery.scores_history) >= self.CONSECUTIVE_REQUIRED and
                all(s >= self.MASTERY_THRESHOLD for s in mastery.scores_history[-self.CONSECUTIVE_REQUIRED:])):
                mastery.is_mastered = True
                mastery.mastered_at = now()

            self.save_mastery(mastery)
```

### Competency Progression Visualization

```
User Progress Dashboard:

SECTOR: Technology
ROLE: Software Engineer
LEVEL: Senior

COMPETENCY MASTERY:
┌────────────────────────┬─────────┬───────────┬────────────┐
│ Competency             │ Score   │ Status    │ Progress   │
├────────────────────────┼─────────┼───────────┼────────────┤
│ System Design          │ 4.2 ★   │ MASTERED  │ ████████░░ │
│ Technical Communication│ 4.0 ★   │ MASTERED  │ ████████░░ │
│ Problem Solving        │ 3.8     │ 2/3       │ ███████░░░ │
│ Leadership             │ 3.5     │ 0/3       │ ██████░░░░ │
│ Collaboration          │ 3.2     │ 0/3       │ ██████░░░░ │
└────────────────────────┴─────────┴───────────┴────────────┘

DIMENSION SCORES (Last Session):
├── Relevance:    4.5 ████████░░
├── Structure:    3.8 ███████░░░
├── Depth:        3.5 ███████░░░
├── Correctness:  4.2 ████████░░
└── Reasoning:    3.2 ██████░░░░

NEXT SESSION FOCUS:
→ 40% Leadership questions
→ 30% Collaboration questions
→ 30% Balanced mix

Sessions until reassessment: 2
```

---

## 6. System Components

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            FRONTEND (React/Next.js)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│  SectorSelector → RoleSelector → LevelSelector → InterviewSession → Results │
└────────────────────────────────────────────────────────────────┬────────────┘
                                                                  │ REST/WebSocket
┌─────────────────────────────────────────────────────────────────▼────────────┐
│                             API LAYER (FastAPI)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  /api/sectors                 → List sectors                                 │
│  /api/sectors/{id}/roles      → Get roles for sector                        │
│  /api/sessions/generate       → Generate adaptive session                   │
│  /api/sessions/{id}/respond   → Submit response                             │
│  /api/sessions/{id}/evaluate  → Trigger LLM evaluation                      │
│  /api/users/{id}/progress     → Get mastery progress                        │
│  /api/users/{id}/recommendations → Get practice suggestions                 │
└────────────────────────────────────────────────────────────────┬────────────┘
                                                                  │
┌──────────────────────────────┬──────────────────────────────────▼────────────┐
│       SESSION GENERATOR      │              LLM EVALUATOR                    │
│  (TypeScript - Deterministic)│         (Python - Isolated)                   │
├──────────────────────────────┼──────────────────────────────────────────────┤
│  • Loads sector templates    │  • Receives structured input                 │
│  • Calculates question mix   │  • Scores against rubrics                    │
│  • Retrieves from DB only    │  • Returns structured output                 │
│  • No generation/hallucinate │  • Validation layer post-LLM                 │
│  • Sequences interview flow  │  • No access to question generation          │
└──────────────────────────────┴──────────────────────────────────────────────┘
                      │                              │
                      │         PostgreSQL           │
                      └──────────────┬───────────────┘
                                     │
┌────────────────────────────────────▼────────────────────────────────────────┐
│                              DATABASE (Neon)                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  sectors │ job_roles │ questions │ bars_anchors │ user_competency_mastery  │
│  levels  │ templates │ rubrics   │ sessions     │ adaptive_session_config   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Service Boundaries

| Service | Responsibility | LLM Access |
|---------|---------------|------------|
| **Session Generator** | Build interview from DB questions | NO |
| **Question Retriever** | Search/filter questions | NO |
| **Response Evaluator** | Score responses against rubrics | YES (isolated) |
| **Feedback Generator** | Generate improvement suggestions | YES (isolated) |
| **Progress Tracker** | Update mastery, detect patterns | NO |
| **Adaptive Engine** | Determine next session focus | NO |

---

## 7. Implementation Phases

### Phase 1: Schema & Data Foundation (Priority: High)
- [ ] Create migration 013: sectors table
- [ ] Create migration 014: sector_competencies table
- [ ] Create migration 015: sector_role_templates table
- [ ] Create migration 016: user_competency_mastery table
- [ ] Create migration 017: adaptive_session_config table
- [ ] Seed 14 sectors with competencies
- [ ] Link existing job_roles to sectors
- [ ] Add sector-specific questions (50+ per sector)

### Phase 2: Sector-Based Session Generation (Priority: High)
- [ ] Extend TypeScript agent for sector awareness
- [ ] Implement sector template resolution
- [ ] Add competency-weighted question selection
- [ ] Update validation for sector constraints
- [ ] Add sector-specific interviewer notes

### Phase 3: LLM Evaluation Pipeline (Priority: High)
- [ ] Create evaluation prompt templates
- [ ] Implement structured LLM input/output
- [ ] Build validation layer (score ranges, evidence)
- [ ] Add retry logic for invalid outputs
- [ ] Integrate with existing scoring schema

### Phase 4: Adaptive Learning Engine (Priority: Medium)
- [ ] Implement mastery tracking logic
- [ ] Build adaptive session generator
- [ ] Create competency progression API
- [ ] Add mastery threshold configuration
- [ ] Implement practice recommendations

### Phase 5: User Experience (Priority: Medium)
- [ ] Sector selection UI
- [ ] Progress dashboard
- [ ] Competency visualization
- [ ] Session history and trends
- [ ] Achievement/gamification

### Phase 6: Content Population (Priority: Ongoing)
- [ ] Government sector questions
- [ ] Healthcare sector questions
- [ ] Finance sector questions
- [ ] Legal sector questions
- [ ] (Continue for all 14 sectors)

---

## 8. LLM Provider Strategy

### Primary: OpenAI GPT-4

```typescript
const evaluationConfig = {
  model: "gpt-4-turbo-preview",
  temperature: 0.3,        // Low for consistency
  max_tokens: 2000,
  response_format: { type: "json_object" },
  seed: 42                 // Reproducibility
};
```

### Fallback: Claude 3.5 Sonnet

```typescript
const fallbackConfig = {
  model: "claude-3-5-sonnet-20241022",
  temperature: 0.3,
  max_tokens: 2000
};
```

### Cost Optimization

| Operation | Model | Est. Tokens | Cost/1000 |
|-----------|-------|-------------|-----------|
| Single Response Eval | GPT-4 | ~1500 | $0.045 |
| Session Eval (12 Q) | GPT-4 | ~18000 | $0.54 |
| Feedback Generation | GPT-3.5 | ~800 | $0.002 |

**Recommendation**: Use GPT-4 for evaluation, GPT-3.5-turbo for feedback generation.

---

## 9. Security Considerations

### Input Sanitization
- Strip HTML/scripts from user responses
- Limit response length (10,000 chars max)
- Rate limit API calls (10/min per user)

### LLM Prompt Injection Prevention
- User responses wrapped in XML tags
- System instructions clearly separated
- Output validation rejects unexpected keys

### Data Privacy
- User responses encrypted at rest
- No PII in LLM prompts (use IDs)
- GDPR-compliant data retention

---

## 10. Metrics & Monitoring

### Key Metrics

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Session generation latency | <500ms | >2s |
| LLM evaluation latency | <10s | >30s |
| Evaluation accuracy (human review) | >90% | <80% |
| User competency improvement rate | +0.3/week | <0.1/week |
| Session completion rate | >80% | <60% |

### Monitoring Dashboards
- LLM cost tracking per user/sector
- Evaluation validation failure rates
- Competency mastery progression
- Question coverage by sector/role

---

## Appendix A: Sample Sector Data

### Technology Sector

```json
{
  "sector": "technology",
  "competencies": [
    {"slug": "system_design", "name": "System Design", "is_core": true},
    {"slug": "algorithms", "name": "Algorithms & Data Structures", "is_core": true},
    {"slug": "code_quality", "name": "Code Quality & Best Practices", "is_core": true},
    {"slug": "debugging", "name": "Debugging & Problem Solving", "is_core": false},
    {"slug": "scalability", "name": "Scalability & Performance", "is_core": false},
    {"slug": "technical_communication", "name": "Technical Communication", "is_core": false}
  ],
  "roles": [
    {"slug": "software_eng", "name": "Software Engineer"},
    {"slug": "data_scientist", "name": "Data Scientist"},
    {"slug": "devops", "name": "DevOps Engineer"},
    {"slug": "frontend_eng", "name": "Frontend Engineer"},
    {"slug": "backend_eng", "name": "Backend Engineer"},
    {"slug": "mobile_eng", "name": "Mobile Engineer"},
    {"slug": "ml_eng", "name": "Machine Learning Engineer"}
  ]
}
```

### Healthcare Sector

```json
{
  "sector": "healthcare",
  "competencies": [
    {"slug": "patient_care", "name": "Patient Care & Safety", "is_core": true},
    {"slug": "clinical_judgment", "name": "Clinical Judgment", "is_core": true},
    {"slug": "hipaa_compliance", "name": "HIPAA & Compliance", "is_core": true},
    {"slug": "documentation", "name": "Medical Documentation", "is_core": false},
    {"slug": "interdisciplinary", "name": "Interdisciplinary Collaboration", "is_core": false},
    {"slug": "crisis_response", "name": "Crisis Response", "is_core": false}
  ],
  "roles": [
    {"slug": "registered_nurse", "name": "Registered Nurse"},
    {"slug": "physician", "name": "Physician"},
    {"slug": "medical_admin", "name": "Medical Administrator"},
    {"slug": "lab_tech", "name": "Laboratory Technician"},
    {"slug": "pharmacist", "name": "Pharmacist"},
    {"slug": "physical_therapist", "name": "Physical Therapist"}
  ]
}
```

---

## Appendix B: Evaluation Prompt Examples

### Behavioral Question Evaluation

```markdown
# Evaluate Behavioral Response (STAR Format)

## Question
"Tell me about a time when you had to lead a team through a difficult project."

## Expected Competencies
- leadership
- problem_solving
- communication

## Candidate Response
"Last year, our team was tasked with migrating our legacy system to the cloud.
We had 3 months and a team of 5. I organized daily standups, created a migration
checklist, and handled stakeholder communication. We finished 2 weeks early with
zero downtime."

## Rubric: STAR Structure
- **Situation (15%)**: Clear context, stakes, constraints
- **Task (20%)**: Specific responsibility and goal
- **Action (35%)**: Detailed steps, personal contribution
- **Result (30%)**: Quantified outcome, impact

Evaluate each STAR component and provide scores 1-5.
```

---

*Document Version: 1.0*
*Last Updated: December 2024*
