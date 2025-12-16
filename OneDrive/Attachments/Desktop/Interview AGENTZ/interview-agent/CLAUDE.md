# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Interview Agent is an AI-powered mock interview platform that generates realistic interview sessions. It consists of two main components:

1. **Python Collector** (`collector/`) - Aggregates interview questions from multiple sources (Kaggle, HuggingFace, GitHub, YouTube transcripts, curated company questions) and populates a Neon PostgreSQL database
2. **TypeScript Agent** (`agent/`) - Retrieves and assembles interview sessions based on role, level, and question category templates

## Common Commands

### Python Collector (root directory)

```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
python scripts/run_migrations.py

# Run the full question collection pipeline (includes transcript collection)
python run_collector.py

# Run transcript collection only (for interview structure learning)
python run_transcript_collector.py

# Format code
black .
isort .

# Run tests
pytest
pytest -v tests/test_something.py::test_specific  # single test
```

### TypeScript Agent (`agent/` directory)

```bash
cd agent

# Install dependencies
npm install

# Build TypeScript
npm run build

# Run in development
npm run dev

# Generate interview session
npm run dev -- --role software_eng --level senior --count 12
npm run dev -- '{"role_slug":"pm","level_slug":"mid","company_style":"faang"}'

# List available roles/levels
npm run dev -- --roles
npm run dev -- --levels
npm run dev -- --stats

# Run tests
npm test
npm run test:watch
```

## Architecture

### Data Flow

```
                    QUESTION COLLECTION
Sources (Kaggle, HF, GitHub, YouTube, curated)
    |
Python Collector (run_collector.py)
    | InterviewCollectionAgent orchestrates all loaders
    | Converts to UnifiedQuestion format
    | DatabaseInserter with fingerprint-based deduplication
    |
    v
Neon PostgreSQL (questions, job_roles, levels, role_templates, followups)
    |
    |                TRANSCRIPT COLLECTION
    |     Mock Interview Videos (YouTube, curated templates)
    |         |
    |     TranscriptParser -> FlowAnalyzer
    |         | Extracts sections, timing, question patterns
    |         v
    |     interview_transcripts, learned_interview_patterns
    |         |
    +---------+
    |
    v
TypeScript Agent (agent/src/)
    | search.ts queries by role/level/category
    | Applies role_templates + learned_patterns
    |
    v
Interview Session (JSON with ordered questions, rubrics, followups)
```

### Key Database Schema

- `questions` - All interview questions with difficulty (1-5), question_type (behavioral/technical/situational/general), tags[], follow_up_questions[]
- `job_roles` - Roles with slugs (e.g., `software_eng`, `pm`, `sdr`)
- `levels` - Career levels (`intern`, `junior`, `mid`, `senior`, `staff`, `principal`, `manager`, `director`) with difficulty_min/max
- `role_templates` - Category mix percentages per role+level (e.g., senior SWE = 45% situational, 35% technical)
- `followups` - Normalized follow-up questions per question

### Collector Modules (`collector/`)

**Question Collection:**
- `agent.py` - Main orchestrator (`InterviewCollectionAgent.run_full_collection()`)
- `db_inserter.py` - Handles deduplication via MD5 fingerprints of normalized question text
- `kaggle_loader.py`, `huggingface_loader.py`, `github_scraper.py` - External data source loaders
- `company_questions.py`, `competency_questions.py`, `industry_questions.py` - Curated question banks

**Transcript Collection (for structure learning):**
- `interview_transcript_collector.py` - YouTube transcript collection, parsing, and flow analysis
- `transcript_db_inserter.py` - Database operations for transcripts and learned patterns

### Agent Modules (`agent/src/`)

- `db/neon.ts` - Database connection using `@neondatabase/serverless`
- `retrieval/search.ts` - Question search with role/level filtering, full-text search, and relevance scoring
- `logic/templates.ts` - Role templates and level adjustments for interview structure
- `logic/assemble.ts` - Core interview assembly with realistic sequencing
- `logic/validate.ts` - Validation and guardrails (no hallucination checks)
- `types/index.ts` - TypeScript interfaces for UserInput, DBQuestion, InterviewSession, etc.

## Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
DATABASE_URL=postgresql://...@neon.tech/...?sslmode=require  # Neon PostgreSQL
OPENAI_API_KEY=sk-...                                        # For AI features
JWT_SECRET=...                                               # Authentication
REDIS_URL=redis://localhost:6379                             # Optional caching
```

## Database Migrations

Migrations are in `sql/migrations/` numbered 001-008. Run sequentially via:

```bash
python scripts/run_migrations.py
```

Key migrations:
- 001-006: Core schema (job_roles, questions, users, sessions, responses, progress)
- 007: Enhanced question fields (context, probe_questions, competency)
- 008: Interview agent additions (levels, role_templates, followups, full-text search index)
- 009: Interview transcripts schema (transcripts, flows, segments, learned_patterns, phrases)

## Question Categories

The system uses four standard categories:
- `behavioral` - Past experience, STAR format responses
- `technical` - Skills, coding, domain knowledge
- `situational` - Hypothetical scenarios, problem-solving
- `general` - Motivation, career goals

## Question Deduplication

The collector uses fingerprint-based deduplication:
1. Normalize text (lowercase, remove punctuation, strip filler words)
2. Take first 50 chars and MD5 hash
3. Skip insert if fingerprint exists in database

## Interview Session Structure

Generated sessions follow a realistic flow:
1. **Warmup** (10-15%) - Easy questions to build rapport
2. **Core** (50-60%) - Main evaluation, alternating categories
3. **Depth** (15-25%) - Harder questions with follow-ups
4. **Wrapup** (10-15%) - Reflection and candidate questions

## Role Templates

Default category distributions (adjustable in `templates.ts`):

| Role | Behavioral | Technical | Situational | General |
|------|------------|-----------|-------------|---------|
| Software Engineer | 15% | 50% | 30% | 5% |
| Product Manager | 25% | 20% | 50% | 5% |
| SDR/Sales | 20% | 10% | 60% | 10% |
| Data Scientist | 15% | 50% | 30% | 5% |

## Validation Rules

The agent enforces:
- **No Hallucination**: All question_text must exist in database exactly
- **Structure Validation**: Proper section ordering (warmup -> core -> depth -> wrapup)
- **Coverage Checks**: Balanced category distribution
- **Rubrics Check**: Identifies questions missing evaluation criteria

## Interview Transcript Collection

The system learns interview structure from mock interview transcripts to understand how to pace and structure interviews based on role and level.

### Transcript Collector (`collector/interview_transcript_collector.py`)

- **YouTubeInterviewCollector** - Collects transcripts from mock interview videos
- **InterviewTranscriptParser** - Parses raw transcripts into structured segments
- **InterviewFlowAnalyzer** - Extracts interview patterns (section timing, question distribution)
- **CuratedInterviewTemplates** - Pre-built templates for common role/level combinations

### Transcript Schema

- `interview_transcripts` - Full transcripts with metadata (source, role, level, company_style)
- `interview_flows` - Extracted structure (section percentages, question counts, pacing)
- `transcript_segments` - Individual Q&A segments with speaker identification
- `learned_interview_patterns` - Aggregated patterns from multiple transcripts
- `interviewer_phrases` - Common transition and followup phrases

### How Structure Learning Works

1. **Collect Transcripts**: From YouTube mock interviews or curated templates
2. **Parse Segments**: Identify speakers (interviewer/candidate), questions, sections
3. **Analyze Flow**: Extract timing, category distribution, followup frequency
4. **Learn Patterns**: Aggregate across transcripts for role+level combinations
5. **Apply Patterns**: Use learned structure when assembling interview sessions

### Curated Templates Available

| Role | Levels | Focus |
|------|--------|-------|
| Software Engineer | junior, senior | Technical + system design |
| Product Manager | mid | Product sense + prioritization |
| SDR/Sales | junior | Roleplay + objection handling |

### Running Transcript Collection

```bash
# Collect curated templates only (fast)
python run_transcript_collector.py

# Include YouTube transcripts (slower, may hit rate limits)
# Edit run_transcript_collector.py: include_youtube=True
```
