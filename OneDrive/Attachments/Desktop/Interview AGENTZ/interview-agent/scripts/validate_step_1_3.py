"""
Validation Script for Step 1.3: Response Endpoints
Tests submit response, score response, and get responses endpoints
"""

import asyncio
import sys
from decimal import Decimal
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, ".")

from api.lib.db import close_pool, init_pool, get_connection
from api.services.response_service import ResponseService, SCORING_DIMENSIONS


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


async def test_submit_response():
    """Test submitting a response"""
    print("\n=== TEST: Submit Response ===")
    session_id = await create_test_session()
    if not session_id:
        return False

    try:
        # Submit a response
        response_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="This is my test answer about leadership.",
            audio_url="https://example.com/audio/test.mp3",
            response_duration_seconds=45,
            follow_ups_asked=["Tell me more about that situation"],
        )

        print(f"[OK] Response submitted: {response_id}")

        # Verify response was saved
        response = await ResponseService.get_response(response_id)
        if not response:
            print("[FAIL] Response not found after save")
            return False

        if response["transcribed_text"] != "This is my test answer about leadership.":
            print("[FAIL] Transcribed text mismatch")
            return False

        if response["question_order"] != 1:
            print("[FAIL] Question order mismatch")
            return False

        print("[OK] Response data verified")

        # Test updating response (same question_order should update)
        updated_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="Updated answer with more details.",
        )

        updated = await ResponseService.get_response(response_id)
        if updated["transcribed_text"] != "Updated answer with more details.":
            print("[FAIL] Response update failed")
            return False

        print("[OK] Response update works")
        return True

    finally:
        await cleanup_test_data(session_id)


async def test_score_response():
    """Test scoring a response"""
    print("\n=== TEST: Score Response ===")
    session_id = await create_test_session()
    if not session_id:
        return False

    try:
        # Submit a response first
        response_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="I led a team of 5 engineers to deliver a critical project on time.",
        )

        # Score the response
        scores = [
            {
                "dimension": "communication",
                "score": 8,
                "feedback": "Clear and concise explanation",
                "highlights": ["Good structure", "Clear examples"],
                "improvements": ["Could add more context"],
            },
            {
                "dimension": "relevance",
                "score": 9,
                "feedback": "Directly addressed the question",
                "highlights": ["On topic"],
                "improvements": [],
            },
            {
                "dimension": "depth",
                "score": 7,
                "feedback": "Good level of detail",
                "highlights": ["Specific numbers"],
                "improvements": ["Could explain challenges"],
            },
            {
                "dimension": "examples",
                "score": 8,
                "feedback": "Strong concrete example",
                "highlights": ["Real project", "Team size mentioned"],
                "improvements": ["Add outcome metrics"],
            },
            {
                "dimension": "structure",
                "score": 7,
                "feedback": "Mostly follows STAR format",
                "highlights": ["Clear situation"],
                "improvements": ["Stronger result statement"],
            },
        ]

        result = await ResponseService.score_response(
            response_id=response_id,
            dimension_scores=scores,
        )

        # Check overall score (average of 8+9+7+8+7 = 39/5 = 7.8)
        expected_overall = Decimal("7.80")
        if result["overall_score"] != expected_overall:
            print(f"[FAIL] Overall score wrong: {result['overall_score']} != {expected_overall}")
            return False

        print(f"[OK] Overall score correct: {result['overall_score']}")

        # Verify scores saved
        response = await ResponseService.get_response(response_id)
        if len(response["dimension_scores"]) != 5:
            print(f"[FAIL] Expected 5 dimension scores, got {len(response['dimension_scores'])}")
            return False

        print("[OK] All dimension scores saved")
        return True

    finally:
        await cleanup_test_data(session_id)


async def test_get_session_responses():
    """Test getting all responses for a session"""
    print("\n=== TEST: Get Session Responses ===")
    session_id = await create_test_session()
    if not session_id:
        return False

    try:
        # Submit multiple responses
        await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="Answer to question 1",
        )
        await ResponseService.submit_response(
            session_id=session_id,
            question_order=2,
            transcribed_text="Answer to question 2",
        )
        await ResponseService.submit_response(
            session_id=session_id,
            question_order=3,
            transcribed_text="Answer to question 3",
        )

        # Get all responses
        responses = await ResponseService.get_session_responses(session_id)

        if len(responses) != 3:
            print(f"[FAIL] Expected 3 responses, got {len(responses)}")
            return False

        print(f"[OK] Got {len(responses)} responses")

        # Check ordering
        for i, r in enumerate(responses):
            if r["question_order"] != i + 1:
                print(f"[FAIL] Response order wrong: {r['question_order']} != {i + 1}")
                return False

        print("[OK] Responses ordered correctly")
        return True

    finally:
        await cleanup_test_data(session_id)


async def test_validation_errors():
    """Test validation error handling"""
    print("\n=== TEST: Validation Errors ===")
    session_id = await create_test_session()
    if not session_id:
        return False

    try:
        # Test invalid session
        try:
            await ResponseService.submit_response(
                session_id=uuid4(),  # Non-existent session
                question_order=1,
                transcribed_text="Test",
            )
            print("[FAIL] Should have raised NotFoundError")
            return False
        except Exception as e:
            if "not found" in str(e).lower():
                print("[OK] Invalid session raises NotFoundError")
            else:
                print(f"[FAIL] Wrong error type: {e}")
                return False

        # Test question order exceeds count
        try:
            await ResponseService.submit_response(
                session_id=session_id,
                question_order=99,  # Exceeds total_questions (5)
                transcribed_text="Test",
            )
            print("[FAIL] Should have raised ValidationError")
            return False
        except Exception as e:
            if "exceeds" in str(e).lower():
                print("[OK] Invalid question_order raises ValidationError")
            else:
                print(f"[FAIL] Wrong error type: {e}")
                return False

        # Test missing dimension scores
        response_id = await ResponseService.submit_response(
            session_id=session_id,
            question_order=1,
            transcribed_text="Test answer",
        )

        try:
            await ResponseService.score_response(
                response_id=response_id,
                dimension_scores=[
                    {"dimension": "communication", "score": 8, "feedback": "Good"},
                    # Missing other 4 dimensions
                ],
            )
            print("[FAIL] Should have raised ValidationError for missing dimensions")
            return False
        except Exception as e:
            if "missing" in str(e).lower():
                print("[OK] Missing dimensions raises ValidationError")
            else:
                print(f"[FAIL] Wrong error type: {e}")
                return False

        return True

    finally:
        await cleanup_test_data(session_id)


async def main():
    """Run all validation tests"""
    print("=" * 50)
    print("STEP 1.3 VALIDATION: Response Endpoints")
    print("=" * 50)

    await init_pool()

    tests = [
        ("Submit Response", test_submit_response),
        ("Score Response", test_score_response),
        ("Get Session Responses", test_get_session_responses),
        ("Validation Errors", test_validation_errors),
    ]

    results = []
    for name, test_fn in tests:
        try:
            passed = await test_fn()
            results.append((name, passed))
        except Exception as e:
            print(f"[FAIL] {name} - Exception: {e}")
            results.append((name, False))

    await close_pool()

    # Summary
    print("\n" + "=" * 50)
    print("STEP 1.3 VALIDATION SUMMARY")
    print("=" * 50)

    all_passed = True
    for name, passed in results:
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {name}")
        if not passed:
            all_passed = False

    print("=" * 50)
    if all_passed:
        print("=== STEP 1.3 VALIDATION PASSED ===")
    else:
        print("=== STEP 1.3 VALIDATION FAILED ===")

    return all_passed


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
