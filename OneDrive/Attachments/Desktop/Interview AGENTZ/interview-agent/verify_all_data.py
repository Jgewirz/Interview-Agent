"""
Verify All Collected Data in Database
Generates comprehensive report of interview data
"""

import os
import sys
import asyncio

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


async def verify_all_data():
    """Generate comprehensive report of all collected data"""

    conn = await asyncpg.connect(DATABASE_URL)

    print("=" * 70)
    print("  INTERVIEW AGENT DATABASE - COMPREHENSIVE DATA REPORT")
    print("=" * 70)

    # 1. Questions Summary
    print("\n" + "-" * 70)
    print("  QUESTIONS SUMMARY")
    print("-" * 70)

    total_questions = await conn.fetchval("SELECT COUNT(*) FROM questions")
    print(f"\n  Total Questions: {total_questions}")

    # By category
    print("\n  By Category:")
    rows = await conn.fetch("""
        SELECT qc.name, COUNT(*) as count
        FROM questions q
        JOIN question_categories qc ON q.category_id = qc.id
        GROUP BY qc.name
        ORDER BY count DESC
    """)
    for row in rows:
        print(f"    - {row['name']}: {row['count']}")

    # By difficulty
    print("\n  By Difficulty:")
    rows = await conn.fetch("""
        SELECT difficulty, COUNT(*) as count
        FROM questions
        GROUP BY difficulty
        ORDER BY difficulty
    """)
    for row in rows:
        print(f"    - Level {row['difficulty']}: {row['count']}")

    # By job role
    print("\n  By Job Role (Top 10):")
    rows = await conn.fetch("""
        SELECT COALESCE(jr.name, 'General') as role, COUNT(*) as count
        FROM questions q
        LEFT JOIN job_roles jr ON q.job_role_id = jr.id
        GROUP BY jr.name
        ORDER BY count DESC
        LIMIT 10
    """)
    for row in rows:
        print(f"    - {row['role']}: {row['count']}")

    # By source (from tags/source_name)
    print("\n  By Source:")
    rows = await conn.fetch("""
        SELECT
            COALESCE(source_name, 'seed_data') as source,
            COUNT(*) as count
        FROM questions
        GROUP BY source_name
        ORDER BY count DESC
        LIMIT 15
    """)
    for row in rows:
        print(f"    - {row['source']}: {row['count']}")

    # 2. Job Roles
    print("\n" + "-" * 70)
    print("  JOB ROLES")
    print("-" * 70)

    roles = await conn.fetch("SELECT name, slug, is_active FROM job_roles ORDER BY name")
    print(f"\n  Total Roles: {len(roles)}")
    for role in roles:
        status = "Active" if role['is_active'] else "Inactive"
        print(f"    - {role['name']} ({role['slug']}) - {status}")

    # 3. Levels
    print("\n" + "-" * 70)
    print("  CAREER LEVELS")
    print("-" * 70)

    levels = await conn.fetch("""
        SELECT name, slug, display_order, difficulty_min, difficulty_max
        FROM levels
        ORDER BY display_order
    """)
    print(f"\n  Total Levels: {len(levels)}")
    for level in levels:
        print(f"    - {level['name']} ({level['slug']}) - Difficulty: {level['difficulty_min']}-{level['difficulty_max']}")

    # 4. Role Templates
    print("\n" + "-" * 70)
    print("  ROLE TEMPLATES (Question Category Distribution)")
    print("-" * 70)

    # Get unique role+level combinations
    role_level_combos = await conn.fetch("""
        SELECT DISTINCT jr.name as role, l.name as level, rt.job_role_id, rt.level_id
        FROM role_templates rt
        JOIN job_roles jr ON rt.job_role_id = jr.id
        JOIN levels l ON rt.level_id = l.id
        ORDER BY jr.name, l.name
    """)

    templates = []
    for combo in role_level_combos:
        cats = await conn.fetch("""
            SELECT category_slug, percentage
            FROM role_templates
            WHERE job_role_id = $1 AND level_id = $2
        """, combo['job_role_id'], combo['level_id'])

        cat_dict = {c['category_slug']: c['percentage'] for c in cats}
        templates.append({
            'role': combo['role'],
            'level': combo['level'],
            'behavioral': cat_dict.get('behavioral', 0),
            'technical': cat_dict.get('technical', 0),
            'situational': cat_dict.get('situational', 0),
            'general': cat_dict.get('general', 0)
        })

    print(f"\n  Total Role+Level Templates: {len(templates)}")
    for t in templates:
        print(f"    - {t['role']} ({t['level']}): B:{t['behavioral']}% T:{t['technical']}% S:{t['situational']}% G:{t['general']}%")

    # 5. Interview Transcripts
    print("\n" + "-" * 70)
    print("  INTERVIEW TRANSCRIPTS")
    print("-" * 70)

    transcripts = await conn.fetchval("SELECT COUNT(*) FROM interview_transcripts")
    flows = await conn.fetchval("SELECT COUNT(*) FROM interview_flows")
    segments = await conn.fetchval("SELECT COUNT(*) FROM transcript_segments")

    print(f"\n  Total Transcripts: {transcripts}")
    print(f"  Interview Flows: {flows}")
    print(f"  Transcript Segments: {segments}")

    # By source type
    print("\n  By Source Type:")
    rows = await conn.fetch("""
        SELECT source_type, COUNT(*) as count
        FROM interview_transcripts
        GROUP BY source_type
        ORDER BY count DESC
    """)
    for row in rows:
        print(f"    - {row['source_type']}: {row['count']}")

    # 6. Learned Interview Patterns
    print("\n" + "-" * 70)
    print("  LEARNED INTERVIEW PATTERNS")
    print("-" * 70)

    patterns = await conn.fetch("""
        SELECT jr.name as role, l.name as level, lip.company_style,
               lip.pattern_name, lip.sample_count, lip.structure
        FROM learned_interview_patterns lip
        JOIN job_roles jr ON lip.job_role_id = jr.id
        JOIN levels l ON lip.level_id = l.id
        ORDER BY jr.name, l.display_order
    """)
    print(f"\n  Total Patterns: {len(patterns)}")
    for p in patterns:
        import json
        structure = json.loads(p['structure']) if p['structure'] else {}
        warmup = structure.get('section_pcts', {}).get('warmup', 0)
        core = structure.get('section_pcts', {}).get('core', 0)
        depth = structure.get('section_pcts', {}).get('depth', 0)
        wrapup = structure.get('section_pcts', {}).get('wrapup', 0)
        print(f"    - {p['role']} ({p['level']}) [{p['company_style']}]: "
              f"Warmup:{warmup}% Core:{core}% Depth:{depth}% Wrapup:{wrapup}% "
              f"(samples: {p['sample_count']})")

    # 7. Interviewer Phrases
    print("\n" + "-" * 70)
    print("  INTERVIEWER PHRASES")
    print("-" * 70)

    phrase_count = await conn.fetchval("SELECT COUNT(*) FROM interviewer_phrases")
    print(f"\n  Total Phrases: {phrase_count}")

    # By type
    print("\n  By Phrase Type:")
    rows = await conn.fetch("""
        SELECT phrase_type, COUNT(*) as count
        FROM interviewer_phrases
        GROUP BY phrase_type
        ORDER BY count DESC
    """)
    for row in rows:
        print(f"    - {row['phrase_type']}: {row['count']}")

    # 8. Scoring Rubrics
    print("\n" + "-" * 70)
    print("  SCORING RUBRICS")
    print("-" * 70)

    rubrics = await conn.fetchval("SELECT COUNT(*) FROM scoring_rubrics")
    print(f"\n  Total Rubrics: {rubrics}")

    # By dimension
    print("\n  By Dimension:")
    rows = await conn.fetch("""
        SELECT dimension, COUNT(*) as count
        FROM scoring_rubrics
        GROUP BY dimension
        ORDER BY count DESC
    """)
    for row in rows:
        print(f"    - {row['dimension']}: {row['count']}")

    # 9. Ideal Answers
    print("\n" + "-" * 70)
    print("  IDEAL ANSWERS")
    print("-" * 70)

    ideal_answers = await conn.fetchval("SELECT COUNT(*) FROM ideal_answers")
    print(f"\n  Total Ideal Answers: {ideal_answers}")

    # 10. Follow-ups
    print("\n" + "-" * 70)
    print("  FOLLOW-UP QUESTIONS")
    print("-" * 70)

    followups = await conn.fetchval("SELECT COUNT(*) FROM followups")
    print(f"\n  Total Follow-ups: {followups}")

    # By trigger
    print("\n  By Trigger Condition:")
    rows = await conn.fetch("""
        SELECT trigger_condition, COUNT(*) as count
        FROM followups
        GROUP BY trigger_condition
        ORDER BY count DESC
    """)
    for row in rows:
        print(f"    - {row['trigger_condition']}: {row['count']}")

    # 11. Sample Questions
    print("\n" + "-" * 70)
    print("  SAMPLE QUESTIONS")
    print("-" * 70)

    print("\n  Technical Questions (3 samples):")
    rows = await conn.fetch("""
        SELECT question_text, difficulty
        FROM questions q
        JOIN question_categories qc ON q.category_id = qc.id
        WHERE qc.name = 'technical'
        ORDER BY RANDOM()
        LIMIT 3
    """)
    for i, row in enumerate(rows, 1):
        print(f"    {i}. [Difficulty {row['difficulty']}] {row['question_text'][:80]}...")

    print("\n  Behavioral Questions (3 samples):")
    rows = await conn.fetch("""
        SELECT question_text, difficulty, competency
        FROM questions q
        JOIN question_categories qc ON q.category_id = qc.id
        WHERE qc.name = 'behavioral'
        ORDER BY RANDOM()
        LIMIT 3
    """)
    for i, row in enumerate(rows, 1):
        competency = row['competency'] or 'general'
        print(f"    {i}. [{competency}] {row['question_text'][:80]}...")

    print("\n  Situational Questions (3 samples):")
    rows = await conn.fetch("""
        SELECT question_text, difficulty
        FROM questions q
        JOIN question_categories qc ON q.category_id = qc.id
        WHERE qc.name = 'situational'
        ORDER BY RANDOM()
        LIMIT 3
    """)
    for i, row in enumerate(rows, 1):
        print(f"    {i}. [Difficulty {row['difficulty']}] {row['question_text'][:80]}...")

    await conn.close()

    # Summary
    print("\n" + "=" * 70)
    print("  SUMMARY")
    print("=" * 70)
    print(f"""
  Database Contents:
  ------------------
  - Questions:          {total_questions}
  - Job Roles:          {len(roles)}
  - Career Levels:      {len(levels)}
  - Role Templates:     {len(templates)}
  - Transcripts:        {transcripts}
  - Interview Patterns: {len(patterns)}
  - Interviewer Phrases: {phrase_count}
  - Scoring Rubrics:    {rubrics}
  - Ideal Answers:      {ideal_answers}
  - Follow-ups:         {followups}

  Dataset Sources Integrated:
  ---------------------------
  - Technical Interview Questions (LeetCode-style, System Design)
  - Behavioral Interview Questions (STAR format, by competency)
  - Data Science Interview Questions (Statistics, ML, SQL)
  - QA Patterns (Multi-hop, Conversational)
  - Dialogue Patterns (MultiWOZ-style)
  - Reverse Interview Questions (Questions for interviewers)
  - Company-specific Questions (FAANG, Startups)
  - Industry-specific Questions (Healthcare, Finance, Tech)
  - Competency-based Questions (Leadership, Problem-solving, etc.)
  """)

    print("=" * 70)
    print("  Data collection and structuring complete!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(verify_all_data())
