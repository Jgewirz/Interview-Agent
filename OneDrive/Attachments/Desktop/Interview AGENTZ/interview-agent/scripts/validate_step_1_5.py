"""
Validation Script for Step 1.5: JWT Authentication
Tests user registration, login, token management, and protected routes
"""

import asyncio
import sys
from uuid import uuid4

# Add parent directory to path
sys.path.insert(0, ".")

from api.lib.db import close_pool, get_connection, init_pool
from api.lib.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from api.services.auth_service import AuthService


async def cleanup_test_user(email: str):
    """Clean up test user"""
    async with get_connection() as conn:
        await conn.execute("DELETE FROM users WHERE email = $1", email.lower())


async def test_password_hashing():
    """Test password hashing utilities"""
    print("\n=== TEST: Password Hashing ===")

    password = "TestPassword123!"

    # Hash password
    hashed = hash_password(password)
    if not hashed:
        print("[FAIL] Password hash is empty")
        return False
    print(f"[OK] Password hashed: {hashed[:20]}...")

    # Verify correct password
    if not verify_password(password, hashed):
        print("[FAIL] Correct password verification failed")
        return False
    print("[OK] Correct password verified")

    # Verify wrong password fails
    if verify_password("WrongPassword", hashed):
        print("[FAIL] Wrong password should not verify")
        return False
    print("[OK] Wrong password rejected")

    return True


async def test_jwt_tokens():
    """Test JWT token creation and validation"""
    print("\n=== TEST: JWT Tokens ===")

    user_id = uuid4()
    email = "test@example.com"

    # Create access token
    access_token = create_access_token(user_id, email)
    if not access_token:
        print("[FAIL] Access token creation failed")
        return False
    print(f"[OK] Access token created: {access_token[:50]}...")

    # Decode access token
    payload = decode_access_token(access_token)
    if not payload:
        print("[FAIL] Access token decode failed")
        return False
    if payload["sub"] != str(user_id):
        print(f"[FAIL] User ID mismatch: {payload['sub']} != {user_id}")
        return False
    if payload["email"] != email:
        print(f"[FAIL] Email mismatch: {payload['email']} != {email}")
        return False
    print("[OK] Access token decoded correctly")

    # Create refresh token
    refresh_token = create_refresh_token(user_id)
    if not refresh_token:
        print("[FAIL] Refresh token creation failed")
        return False
    print(f"[OK] Refresh token created: {refresh_token[:50]}...")

    # Decode refresh token
    payload = decode_refresh_token(refresh_token)
    if not payload:
        print("[FAIL] Refresh token decode failed")
        return False
    if payload["sub"] != str(user_id):
        print(f"[FAIL] User ID mismatch in refresh token")
        return False
    print("[OK] Refresh token decoded correctly")

    # Invalid token should fail
    invalid_payload = decode_access_token("invalid.token.here")
    if invalid_payload is not None:
        print("[FAIL] Invalid token should return None")
        return False
    print("[OK] Invalid token rejected")

    return True


async def test_user_registration():
    """Test user registration"""
    print("\n=== TEST: User Registration ===")

    test_email = f"test_{uuid4().hex[:8]}@example.com"

    try:
        # Register new user
        result = await AuthService.register_user(
            email=test_email,
            password="TestPassword123!",
            full_name="Test User",
            target_job_role_slug="software_eng",
        )

        if not result.get("user_id"):
            print("[FAIL] No user_id returned")
            return False
        print(f"[OK] User registered: {result['user_id']}")

        if result["email"] != test_email.lower():
            print(f"[FAIL] Email mismatch: {result['email']}")
            return False
        print("[OK] Email stored correctly (lowercased)")

        # Try to register same email again
        try:
            await AuthService.register_user(
                email=test_email,
                password="AnotherPassword123!",
            )
            print("[FAIL] Duplicate email should raise error")
            return False
        except Exception as e:
            if "already registered" in str(e).lower():
                print("[OK] Duplicate email rejected")
            else:
                print(f"[FAIL] Wrong error: {e}")
                return False

        return True

    finally:
        await cleanup_test_user(test_email)


async def test_user_login():
    """Test user login"""
    print("\n=== TEST: User Login ===")

    test_email = f"test_{uuid4().hex[:8]}@example.com"
    test_password = "TestPassword123!"

    try:
        # Register user first
        await AuthService.register_user(
            email=test_email,
            password=test_password,
            full_name="Login Test User",
        )

        # Login with correct credentials
        result = await AuthService.login_user(
            email=test_email,
            password=test_password,
        )

        if not result.get("user"):
            print("[FAIL] No user info returned")
            return False
        print(f"[OK] Login successful for: {result['user']['email']}")

        if not result.get("tokens"):
            print("[FAIL] No tokens returned")
            return False

        tokens = result["tokens"]
        if not tokens.get("access_token"):
            print("[FAIL] No access token")
            return False
        if not tokens.get("refresh_token"):
            print("[FAIL] No refresh token")
            return False
        print("[OK] Tokens generated")

        # Login with wrong password
        try:
            await AuthService.login_user(
                email=test_email,
                password="WrongPassword",
            )
            print("[FAIL] Wrong password should fail")
            return False
        except Exception as e:
            if "invalid" in str(e).lower():
                print("[OK] Wrong password rejected")
            else:
                print(f"[FAIL] Wrong error: {e}")
                return False

        # Login with non-existent email
        try:
            await AuthService.login_user(
                email="nonexistent@example.com",
                password=test_password,
            )
            print("[FAIL] Non-existent email should fail")
            return False
        except Exception as e:
            if "invalid" in str(e).lower():
                print("[OK] Non-existent email rejected")
            else:
                print(f"[FAIL] Wrong error: {e}")
                return False

        return True

    finally:
        await cleanup_test_user(test_email)


async def test_token_refresh():
    """Test token refresh"""
    print("\n=== TEST: Token Refresh ===")

    test_email = f"test_{uuid4().hex[:8]}@example.com"

    try:
        # Register and login
        await AuthService.register_user(
            email=test_email,
            password="TestPassword123!",
        )

        login_result = await AuthService.login_user(
            email=test_email,
            password="TestPassword123!",
        )

        refresh_token = login_result["tokens"]["refresh_token"]

        # Refresh tokens
        new_tokens = await AuthService.refresh_tokens(refresh_token)

        if not new_tokens.get("access_token"):
            print("[FAIL] No new access token")
            return False
        if not new_tokens.get("refresh_token"):
            print("[FAIL] No new refresh token")
            return False
        print("[OK] Tokens refreshed successfully")

        # Verify new access token works
        payload = decode_access_token(new_tokens["access_token"])
        if not payload:
            print("[FAIL] New access token is invalid")
            return False
        print("[OK] New access token is valid")

        # Invalid refresh token
        try:
            await AuthService.refresh_tokens("invalid.refresh.token")
            print("[FAIL] Invalid refresh token should fail")
            return False
        except Exception as e:
            if "invalid" in str(e).lower() or "expired" in str(e).lower():
                print("[OK] Invalid refresh token rejected")
            else:
                print(f"[FAIL] Wrong error: {e}")
                return False

        return True

    finally:
        await cleanup_test_user(test_email)


async def test_profile_operations():
    """Test profile get/update"""
    print("\n=== TEST: Profile Operations ===")

    test_email = f"test_{uuid4().hex[:8]}@example.com"

    try:
        # Register user
        result = await AuthService.register_user(
            email=test_email,
            password="TestPassword123!",
            full_name="Original Name",
        )
        user_id = result["user_id"]

        # Get profile
        profile = await AuthService.get_user_by_id(user_id)
        if not profile:
            print("[FAIL] Could not get profile")
            return False
        if profile["full_name"] != "Original Name":
            print("[FAIL] Full name mismatch")
            return False
        print("[OK] Profile retrieved")

        # Update profile
        updated = await AuthService.update_profile(
            user_id=user_id,
            full_name="Updated Name",
            target_job_role_slug="pm",
        )
        if updated["full_name"] != "Updated Name":
            print("[FAIL] Name not updated")
            return False
        print("[OK] Profile updated")

        return True

    finally:
        await cleanup_test_user(test_email)


async def test_password_change():
    """Test password change"""
    print("\n=== TEST: Password Change ===")

    test_email = f"test_{uuid4().hex[:8]}@example.com"

    try:
        # Register user
        result = await AuthService.register_user(
            email=test_email,
            password="OldPassword123!",
        )
        user_id = result["user_id"]

        # Change password
        success = await AuthService.change_password(
            user_id=user_id,
            current_password="OldPassword123!",
            new_password="NewPassword456!",
        )
        if not success:
            print("[FAIL] Password change failed")
            return False
        print("[OK] Password changed")

        # Login with new password
        login_result = await AuthService.login_user(
            email=test_email,
            password="NewPassword456!",
        )
        if not login_result:
            print("[FAIL] Login with new password failed")
            return False
        print("[OK] Login with new password successful")

        # Old password should fail
        try:
            await AuthService.login_user(
                email=test_email,
                password="OldPassword123!",
            )
            print("[FAIL] Old password should not work")
            return False
        except Exception:
            print("[OK] Old password rejected")

        return True

    finally:
        await cleanup_test_user(test_email)


async def main():
    """Run all validation tests"""
    print("=" * 50)
    print("STEP 1.5 VALIDATION: JWT Authentication")
    print("=" * 50)

    await init_pool()

    tests = [
        ("Password Hashing", test_password_hashing),
        ("JWT Tokens", test_jwt_tokens),
        ("User Registration", test_user_registration),
        ("User Login", test_user_login),
        ("Token Refresh", test_token_refresh),
        ("Profile Operations", test_profile_operations),
        ("Password Change", test_password_change),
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
    print("STEP 1.5 VALIDATION SUMMARY")
    print("=" * 50)

    all_passed = True
    for name, passed in results:
        status = "[OK]" if passed else "[FAIL]"
        print(f"{status} {name}")
        if not passed:
            all_passed = False

    print("=" * 50)
    if all_passed:
        print("=== STEP 1.5 VALIDATION PASSED ===")
    else:
        print("=== STEP 1.5 VALIDATION FAILED ===")

    return all_passed


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
