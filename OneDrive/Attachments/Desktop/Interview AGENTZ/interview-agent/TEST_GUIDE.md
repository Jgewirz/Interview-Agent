# Testing the Interview Agent LLM System

## Quick Start

### 1. Run Mock Tests (No API Key Required)

```bash
cd interview-agent
python test_llm_system.py
```

This runs all tests with mock data - validates structure, knowledge base, and logic.

### 2. Run Tests with Real OpenAI API

```bash
# Set your OpenAI API key
set OPENAI_API_KEY=sk-your-api-key-here

# Run tests (will use real LLM)
python test_llm_system.py
```

### 3. Interactive Testing Mode

```bash
python test_llm_system.py --interactive
```

Commands in interactive mode:
- `sectors` - List all 14 sectors
- `competencies healthcare` - Show healthcare competencies
- `generate technology software_engineer senior` - Generate a question
- `interview healthcare nurse mid` - Start full interview
- `evaluate` - Evaluate a response (requires API key)

---

## Test Components

### 1. Knowledge Base Test
Verifies all 14 sectors and 8 levels are defined with proper context.

```bash
python test_llm_system.py --test knowledge
```

### 2. Question Generation Test
Tests hybrid question generation (DB-first, synthetic fallback).

```bash
python test_llm_system.py --test generation
```

### 3. Response Evaluation Test
Tests LLM evaluation with validation layer.

```bash
python test_llm_system.py --test evaluation
```

### 4. Adaptive Engine Test
Tests the adaptive learning loop.

```bash
python test_llm_system.py --test adaptive
```

### 5. End-to-End Test
Simulates complete interview flow.

```bash
python test_llm_system.py --test e2e
```

---

## Testing with Real LLM

### Option A: Environment Variable

```bash
# Windows CMD
set OPENAI_API_KEY=sk-your-key

# Windows PowerShell
$env:OPENAI_API_KEY="sk-your-key"

# Linux/Mac
export OPENAI_API_KEY=sk-your-key

# Then run tests
python test_llm_system.py
```

### Option B: Create .env File

Create `interview-agent/.env`:
```
OPENAI_API_KEY=sk-your-api-key-here
```

Then modify the test to load it:
```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Manual Testing Examples

### Generate a Healthcare Question

```python
import asyncio
from agent.synthetic_generator import generate_question_for_context

async def test():
    question = await generate_question_for_context(
        sector="healthcare",
        role="registered_nurse",
        level="senior",
        category="situational",
        competencies=["patient_care", "crisis_response"],
        difficulty=4,
    )
    print(f"Question: {question.question_text}")
    print(f"Ideal Answer Elements: {question.ideal_answer_elements}")
    print(f"Followups: {question.followup_questions}")

asyncio.run(test())
```

### Evaluate a Response

```python
import asyncio
from agent.llm_evaluator import evaluate_response, QuestionCategory

async def test():
    output, validation = await evaluate_response(
        question_text="Tell me about a time you handled a difficult patient.",
        response_text="Last month I had a patient who was very upset about wait times...",
        sector="Healthcare",
        role="Registered Nurse",
        level="Senior",
        category=QuestionCategory.BEHAVIORAL,
        competencies=["patient_care", "communication"],
    )
    print(f"Overall Score: {output.overall_score}/5")
    print(f"Band: {output.overall_band}")
    for score in output.scores:
        print(f"  {score.dimension_slug}: {score.score}/5")

asyncio.run(test())
```

### Start Adaptive Interview

```python
import asyncio
from agent.adaptive_engine import start_adaptive_interview

async def test():
    session, progress = await start_adaptive_interview(
        user_id="test-user",
        sector="finance",
        role="analyst",
        level="mid",
    )
    print(f"Generated {len(session.questions)} questions")
    print(f"Focus areas: {session.focus_areas}")
    for q in session.questions:
        print(f"  [{q.section}] {q.question_text[:60]}...")

asyncio.run(test())
```

---

## Expected Costs (OpenAI API)

| Operation | Model | Tokens | Est. Cost |
|-----------|-------|--------|-----------|
| Generate 1 question | GPT-4-turbo | ~1,500 | ~$0.02 |
| Evaluate 1 response | GPT-4-turbo | ~1,500 | ~$0.02 |
| Full interview (12 Q) | GPT-4-turbo | ~3,000 | ~$0.05 |
| Evaluate full session | GPT-4-turbo | ~18,000 | ~$0.30 |

**Tip**: For cheaper testing, modify `llm_evaluator.py` to use `gpt-3.5-turbo` instead.

---

## Troubleshooting

### "OPENAI_API_KEY not set"
Set the environment variable before running tests.

### "Module not found"
Make sure you're in the `interview-agent` directory:
```bash
cd interview-agent
python test_llm_system.py
```

### "Invalid API key"
Check your OpenAI API key is correct and has credits.

### "Rate limit exceeded"
Add delays between API calls or upgrade your OpenAI plan.

---

## What the Tests Validate

| Test | Validates |
|------|-----------|
| Knowledge Base | All 14 sectors defined with competencies |
| Question Generation | Questions generated with proper structure |
| Response Evaluation | Scores in 1-5 range, evidence verified |
| Adaptive Engine | Sessions generated, progress tracked |
| End-to-End | Complete flow works together |

---

## Next Steps After Testing

1. **Connect to Database**: Replace mock DB queries with real PostgreSQL
2. **Add More Questions**: Populate database with sector-specific questions
3. **Build API**: Create FastAPI endpoints for frontend
4. **Add Authentication**: Implement user login/session management
5. **Deploy**: Host on cloud with proper secrets management
