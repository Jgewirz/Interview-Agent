# Interview Agent

AI-powered mock interview session generator that creates realistic, structured interviews from a PostgreSQL database of interview questions.

## Features

- **Database-Driven**: All questions come from the database - no hallucination
- **Role-Aware**: Customized question mix for different roles (Software Engineer, PM, Sales, etc.)
- **Level-Adjusted**: Difficulty and depth expectations scale with career level
- **Realistic Sequencing**: Warm-up → Core → Depth → Wrap-up interview flow
- **Validation**: Built-in checks for session structure and question authenticity
- **Extensible**: Add new roles, levels, and templates via config or database

## Installation

```bash
cd agent
npm install
```

## Environment Setup

Create a `.env` file in the `interview-agent` directory:

```env
DATABASE_URL=postgresql://user:password@host/database?sslmode=require
```

## Usage

### CLI Commands

```bash
# Show help
npm run dev -- --help

# List available roles
npm run dev -- --roles

# List available levels
npm run dev -- --levels

# Show database statistics
npm run dev -- --stats

# Generate an interview session
npm run dev -- --role software_eng --level senior --count 12

# With company style and focus tags
npm run dev -- --role pm --level mid --style faang --tags product_sense,metrics

# JSON input format
npm run dev -- '{"role_slug":"ae","level_slug":"mid","company_style":"startup","question_count":10}'
```

### Programmatic Usage

```typescript
import { assembleInterviewSession, validateSession } from './src';

const input = {
  role_slug: 'software_eng',
  level_slug: 'senior',
  company_style: 'faang',
  focus_tags: ['system_design', 'leadership'],
  interview_length_minutes: 45,
  question_count: 12
};

const session = await assembleInterviewSession(input);

// Validate the session
const validation = await validateSession(session);
console.log(validation.summary);
```

## Input Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `role_slug` | string | Yes | Role identifier (e.g., `software_eng`, `pm`, `sdr`) |
| `level_slug` | string | Yes | Level identifier (e.g., `junior`, `mid`, `senior`, `staff`) |
| `company_style` | string | No | Interview style: `faang`, `startup`, `enterprise`, `consulting` |
| `focus_tags` | string[] | No | Focus areas (e.g., `['system_design', 'leadership']`) |
| `interview_length_minutes` | number | No | Target interview length (default: 30) |
| `question_count` | number | No | Number of questions (default: 10) |

## Output Format

```json
{
  "meta": {
    "role_slug": "software_eng",
    "level_slug": "senior",
    "role_name": "Software Engineer",
    "level_name": "Senior",
    "interview_length_minutes": 45,
    "question_count": 12,
    "template_used": "database",
    "coverage": {
      "behavioral": 2,
      "technical": 5,
      "situational": 4,
      "general": 1
    }
  },
  "session": [
    {
      "order": 1,
      "section": "warmup",
      "question_id": "uuid-here",
      "category": "general",
      "question_text": "Tell me about yourself.",
      "competency": ["communication"],
      "expected_depth_by_level": "System-level thinking, mentors others...",
      "rubric_good_signals": ["Clear narrative", "Relevant experience"],
      "rubric_red_flags": ["Rambling", "No clear structure"],
      "followups": ["What aspects are most relevant?"],
      "timebox_minutes": 3
    }
  ],
  "notes_for_interviewer": [
    "Probe for system-level thinking and leadership.",
    "For depth questions, use follow-ups if candidate gives shallow answers."
  ]
}
```

## Interview Structure

Sessions follow a realistic interview flow:

1. **Warmup (10-15%)**: Easy questions to build rapport
2. **Core (50-60%)**: Main evaluation questions, alternating categories
3. **Depth (15-25%)**: Harder questions with follow-ups
4. **Wrapup (10-15%)**: Reflection and candidate questions

## Role Templates

Default question distribution by role:

| Role | Behavioral | Technical | Situational | General |
|------|------------|-----------|-------------|---------|
| Software Engineer | 15% | 50% | 30% | 5% |
| Product Manager | 25% | 20% | 50% | 5% |
| SDR/Sales | 20% | 10% | 60% | 10% |
| Data Scientist | 15% | 50% | 30% | 5% |
| UX Designer | 20% | 30% | 45% | 5% |

Templates adjust based on level (seniors get more situational/system design).

## Level Adjustments

| Level | Difficulty Range | Focus |
|-------|------------------|-------|
| Junior | 1-3 | Fundamentals, learning ability |
| Mid | 2-4 | Project ownership, standard complexity |
| Senior | 3-5 | System design, mentoring, leadership |
| Staff | 4-5 | Cross-team influence, strategy |
| Manager | 3-5 | People leadership, team building |

## Validation

The agent includes multiple validation layers:

- **No Hallucination Check**: Verifies all questions exist in database
- **Text Match Verification**: Ensures question text matches DB exactly
- **Structure Validation**: Checks section ordering and coverage
- **Rubrics Check**: Identifies questions missing evaluation criteria

## Testing

```bash
# Run all tests
npm test

# Run with watch mode
npm run test:watch
```

## Project Structure

```
agent/
├── src/
│   ├── db/
│   │   └── neon.ts          # Database connection
│   ├── retrieval/
│   │   └── search.ts        # Question search functions
│   ├── logic/
│   │   ├── templates.ts     # Role templates config
│   │   ├── assemble.ts      # Session assembly logic
│   │   └── validate.ts      # Validation functions
│   ├── types/
│   │   └── index.ts         # TypeScript types
│   └── index.ts             # CLI entry point
├── tests/
│   ├── templates.test.ts
│   ├── validate.test.ts
│   └── sequencing.test.ts
├── package.json
├── tsconfig.json
└── README.md
```

## Database Schema

Required tables:

- `job_roles` - Available roles with slugs
- `levels` - Career levels with difficulty ranges
- `questions` - Interview questions with metadata
- `question_categories` - Question types
- `role_templates` - Category mix per role+level
- `followups` - Follow-up questions

See `sql/migrations/008_interview_agent_schema.sql` for full schema.

## Extending

### Adding a New Role

1. Insert into `job_roles` table with a unique slug
2. Add role templates to `role_templates` table
3. Optionally add to `DEFAULT_ROLE_TEMPLATES` in `templates.ts`

### Adding Questions

Questions should include:
- `question_text`: The actual question
- `question_type`: behavioral, technical, situational, or general
- `difficulty`: 1-5 scale
- `tags`: Array of relevant tags
- `follow_up_questions`: JSONB array of follow-ups
- `rubric_good_signals`: JSONB array of positive indicators
- `rubric_red_flags`: JSONB array of warning signs

## License

MIT
