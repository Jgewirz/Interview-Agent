"""
Validation Script for Step 1.4: OpenAI Scoring Service
Tests GPT-4 AI scoring integration
"""

import asyncio
import sys
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, ".")

from api.lib.db import close_pool, get_connection, init_pool
from api.services.openai_service import OpenAIService
from api.services.response_service import ResponseService


async def create_test_session():
    """Create a test interview session and return its ID"""
    async with get_connection() as conn:
        # Get a valid job_role_id
        role = await conn.fetchrow("SELECT id FROM job_roles LIMIT 1")
        if not role:
            print("[FAIL] No job roles in database")
            return None

        # Create test session
        session_id = uuid4()
        await conn.execute(
            """
            INSERT INTO interview_sessions (id, job_role_id, question_count, status)
            VALUES ($1, $2, 5, 'in_progress')
            """,
            session_id,
            role["id"],
        )
        return session_id


async def cleanup_test_data(session_id):
    """Clean up test data"""
    async with get_connection() as conn:
        await conn.execute("DELETE FROM interview_sessions WHERE id = $1", session_id)


async def test_openai_health():
    """Test OpenAI API connectivity"""
    print("\n=== TEST: OpenAI API Health Check ===")
    try:
        result = await OpenAIService.check_api_health()
        if result["status"] == "healthy":
            print(f"[OK] OpenAI API is healthy")
            print(f"     Model: {result['model']}")
            return True
        else:
            print(f"[FAIL] OpenAI API error: {result.get('error')}")
            return False
    except Exception as e:
        print(f"[FAIL] Exception: {e}")
        return False


async def test_ai_scoring():
    """Test AI scoring with a sample response"""
    print("\n=== TEST: AI Scoring ===")

    question_text = "Tell me about a time when you had to lead a team through a difficult project."
    response_text = """
    At my previous company, I led a team of 5 engineers to migrate our legacy payment system
    to a new microservices architecture. The project was challenging because we had to maintain
    100% uptime during the transition. I organized daily standups, created a detailed migration
    plan with rollback procedures, and assigned clear ownership for each component.

    We completed the migration in 3 months, ahead of schedule, and reduced payment processing
    time by 40%. The key was breaking down the large problem into smaller, manageable pieces
    and maintaining clear communication throughout.
    """

    try:
        result = await OpenAIService.score_response(
            question_text=question_text,
            response_text=response_text,
            question_type="behavioral",
            rubric_good_signals=["Uses STAR format", "Provides specific metrics", "Shows leadership"],
            rubric_red_flags=["Vague answers", "No concrete examples", "Takes sole credit"],
            role_name="Software Engineer",
            level_name="Senior",
        )

        # Check we got all 5 dimensions
        dimensions = result.get("dimensions", [])
        if len(dimensions) != 5:
            print(f"[FAIL] Expected 5 dimensions, got {len(dimensions)}")
            return False

        print(f"[OK] Got {len(dimensions)} dimension scores")

        # Check scores are valid
        for dim in dimensions:
            if not (1 <= dim["score"] <= 10):
                print(f"[FAIL] Invalid score for {dim['dimension']}: {dim['score']}")
                return False
            print(f"     {dim['dimension']}: {dim['score']}/10 - {dim['feedback'][:50]}...")

        # Check overall feedback
        if result.get("overall_feedback"):
            print(f"[OK] Got overall feedback: {result['overall_feedback'][:100]}...")
        else:
            print("[WARN] No overall feedback received")

        print(f"[OK] Model used: {result.get('model_used', 'unknown')}")
        return True

    except Exception as e:
        print(f"[FAIL] AI scoring error: {e}")
        return False


async def test_ai_scoring_integration():
    """Test full integration: submit response -> AI score"""
    print("\n=== TEST: Full AI Scoring Integration ===")
    session_id = await create_test_session()
    if not session_id:
        return False

    try:
        # Submit a response
        response_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="""
            In my role as a product manager, I noticed our user onboarding had a 60% drop-off rate.
            I analyzed user behavior data, conducted 20 user interviews, and identified that the
            sign-up form was too long. I proposed a simplified 3-step onboarding flow and A/B tested
            it with 10% of new users. The results showed a 35% improvement in completion rates.
            I presented the data to leadership and we rolled it out to all users within 2 weeks.
            """,
            response_duration_seconds=90,
        )
        print(f"[OK] Response submitted: {response_id}")

        # AI score the response
        result = await ResponseService.ai_score_response(
            response_id=response_id,
            question_text="Describe a time when you identified and solved a significant problem at work.",
            question_type="behavioral",
            role_name="Product Manager",
            level_name="Mid-level",
        )

        # Verify scores saved
        if result.get("overall_score"):
            print(f"[OK] Overall score: {result['overall_score']}")
        else:
            print("[FAIL] No overall score")
            return False

        # Verify we can retrieve the scored response
        saved_response = await ResponseService.get_response(response_id)
        if not saved_response:
            print("[FAIL] Could not retrieve scored response")
            return False

        if len(saved_response["dimension_scores"]) != 5:
            print(f"[FAIL] Expected 5 saved dimensions, got {len(saved_response['dimension_scores'])}")
            return False

        print(f"[OK] All 5 dimension scores saved to database")

        # Check AI-specific metadata
        if result.get("model_used"):
            print(f"[OK] Model used: {result['model_used']}")

        if result.get("overall_feedback"):
            print(f"[OK] Overall feedback received")

        return True

    except Exception as e:
        print(f"[FAIL] Integration test error: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        await cleanup_test_data(session_id)


async def test_followup_generation():
    """Test follow-up question generation"""
    print("\n=== TEST: Follow-up Question Generation ===")

    question_text = "What are your greatest strengths?"
    response_text = "I'm a hard worker and I'm good with people."

    # Simulate low scores
    dimension_scores = [
        {"dimension": "communication", "score": 5, "feedback": "Too brief"},
        {"dimension": "relevance", "score": 6, "feedback": "On topic but vague"},
        {"dimension": "depth", "score": 3, "feedback": "Lacks detail"},
        {"dimension": "examples", "score": 2, "feedback": "No concrete examples"},
        {"dimension": "structure", "score": 4, "feedback": "No framework used"},
    ]

    try:
        followup = await OpenAIService.generate_followup_question(
            question_text=question_text,
            response_text=response_text,
            dimension_scores=dimension_scores,
        )

        if followup and len(followup) > 10:
            print(f"[OK] Follow-up generated: {followup}")
            return True
        else:
            print(f"[FAIL] Invalid follow-up: {followup}")
            return False

    except Exception as e:
        print(f"[FAIL] Follow-up generation error: {e}")
        return False


async def main():
    """Run all validation tests"""
    print("=" * 50)
    print("STEP 1.4 VALIDATION: OpenAI Scoring Service")
    print("=" * 50)

    await init_pool()

    tests = [
        ("OpenAI API Health", test_openai_health),
        ("AI Scoring", test_ai_scoring),
        ("AI Scoring Integration", test_ai_scoring_integration),
        ("Follow-up Generation", test_followup_generation),
    ]

    results = []
    for name, test_fn in tests:
        try:
            passed = await test_fn()
            results.append((name, passed))
        except Exception as e:
            print(f"[FAIL] {name} - Exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    await close_pool()

    # Summary
    print("\n" + "=" * 50)
    print("STEP 1.4 VALIDATION SUMMARY")
    print("=" * 50)

    all_passed = True
    for name, passed in results:
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {name}")
        if not passed:
            all_passed = False

    print("=" * 50)
    if all_passed:
        print("=== STEP 1.4 VALIDATION PASSED ===")
    else:
        print("=== STEP 1.4 VALIDATION FAILED ===")

    return all_passed


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
