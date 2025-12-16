"""
Calibration Review Workflow

This module implements the human review workflow for LLM-generated
calibration examples. Reviewers can:

1. View pending examples
2. Adjust scores if needed
3. Approve or reject examples
4. Add review notes

Only verified examples are used for few-shot calibration.
"""

import asyncio
import json
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class ReviewStatus(str, Enum):
    PENDING = "pending"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"


@dataclass
class CalibrationReviewItem:
    """An item in the review queue."""
    queue_id: str
    example_id: str
    status: ReviewStatus
    priority: int

    # Example details
    question_text: str
    question_category: str
    response_text: str
    sector_slug: str
    role_slug: str
    level_slug: str

    # Original LLM scores
    original_overall_score: float
    original_dimension_scores: dict

    # Review metadata
    assigned_to: Optional[str] = None
    assigned_at: Optional[datetime] = None
    reviewer_notes: Optional[str] = None

    # Adjusted scores (if reviewer changed them)
    adjusted_overall_score: Optional[float] = None
    adjusted_dimension_scores: Optional[dict] = None


@dataclass
class ReviewDecision:
    """A reviewer's decision on a calibration example."""
    example_id: str
    reviewer_id: str
    status: ReviewStatus

    # Score adjustments (optional)
    adjusted_overall_score: Optional[float] = None
    adjusted_dimension_scores: Optional[dict] = None

    # Notes
    reviewer_notes: str = ""
    rejection_reason: Optional[str] = None


class CalibrationReviewSystem:
    """
    Human review workflow for calibration examples.

    Examples go through this workflow:
    1. LLM generates example -> status = pending
    2. Reviewer claims example -> status = in_review
    3. Reviewer adjusts scores and approves/rejects
    4. Approved examples -> is_verified = true (used for calibration)
    """

    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string or os.environ.get("DATABASE_URL")
        self._pool = None

    async def _get_pool(self):
        """Get or create connection pool."""
        if self._pool is None:
            try:
                import asyncpg
                self._pool = await asyncpg.create_pool(self.connection_string)
            except ImportError:
                raise ImportError("asyncpg package required: pip install asyncpg")
        return self._pool

    async def get_pending_reviews(
        self,
        limit: int = 20,
        sector_slug: Optional[str] = None,
        role_slug: Optional[str] = None,
    ) -> list[CalibrationReviewItem]:
        """Get pending review items, optionally filtered by context."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            query = """
                SELECT
                    q.id as queue_id,
                    q.example_id,
                    q.status,
                    q.priority,
                    q.assigned_to,
                    q.assigned_at,
                    q.reviewer_notes,
                    e.question_text,
                    e.question_category,
                    e.response_text,
                    e.sector_slug,
                    e.role_slug,
                    e.level_slug,
                    e.expert_overall_score,
                    e.expert_dimension_scores
                FROM calibration_review_queue q
                JOIN calibration_examples e ON q.example_id = e.id
                WHERE q.status = 'pending'
            """
            params = []
            param_idx = 1

            if sector_slug:
                query += f" AND e.sector_slug = ${param_idx}"
                params.append(sector_slug)
                param_idx += 1

            if role_slug:
                query += f" AND e.role_slug = ${param_idx}"
                params.append(role_slug)
                param_idx += 1

            query += f" ORDER BY q.priority ASC, e.created_at ASC LIMIT ${param_idx}"
            params.append(limit)

            rows = await conn.fetch(query, *params)

            items = []
            for row in rows:
                dimension_scores = row["expert_dimension_scores"]
                if isinstance(dimension_scores, str):
                    dimension_scores = json.loads(dimension_scores)

                items.append(CalibrationReviewItem(
                    queue_id=str(row["queue_id"]),
                    example_id=str(row["example_id"]),
                    status=ReviewStatus(row["status"]),
                    priority=row["priority"],
                    question_text=row["question_text"],
                    question_category=row["question_category"],
                    response_text=row["response_text"],
                    sector_slug=row["sector_slug"],
                    role_slug=row["role_slug"],
                    level_slug=row["level_slug"],
                    original_overall_score=float(row["expert_overall_score"]),
                    original_dimension_scores=dimension_scores,
                    assigned_to=row["assigned_to"],
                    assigned_at=row["assigned_at"],
                    reviewer_notes=row["reviewer_notes"],
                ))

            return items

    async def claim_for_review(
        self,
        queue_id: str,
        reviewer_id: str,
    ) -> bool:
        """Claim an example for review. Returns True if successful."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            result = await conn.execute("""
                UPDATE calibration_review_queue
                SET status = 'in_review',
                    assigned_to = $2,
                    assigned_at = NOW()
                WHERE id = $1 AND status = 'pending'
            """, queue_id, reviewer_id)

            return "UPDATE 1" in result

    async def submit_review(self, decision: ReviewDecision) -> bool:
        """
        Submit a review decision for a calibration example.

        If approved:
        - Updates calibration_examples.is_verified = true
        - Applies any score adjustments

        If rejected:
        - Records rejection reason
        - Example not used for calibration
        """
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            async with conn.transaction():
                # Update the review queue
                await conn.execute("""
                    UPDATE calibration_review_queue
                    SET status = $2,
                        reviewer_notes = $3,
                        rejection_reason = $4,
                        adjusted_scores = $5,
                        completed_at = NOW()
                    WHERE example_id = $1
                """,
                    decision.example_id,
                    decision.status.value,
                    decision.reviewer_notes,
                    decision.rejection_reason,
                    json.dumps(decision.adjusted_dimension_scores) if decision.adjusted_dimension_scores else None,
                )

                # If approved, update the calibration example
                if decision.status == ReviewStatus.APPROVED:
                    update_query = """
                        UPDATE calibration_examples
                        SET is_verified = true,
                            reviewed_by = $2,
                            reviewed_at = NOW(),
                            review_notes = $3
                    """
                    params = [decision.example_id, decision.reviewer_id, decision.reviewer_notes]

                    # Apply score adjustments if provided
                    if decision.adjusted_overall_score is not None:
                        update_query += ", expert_overall_score = $4"
                        params.append(decision.adjusted_overall_score)

                    if decision.adjusted_dimension_scores is not None:
                        idx = len(params) + 1
                        update_query += f", expert_dimension_scores = ${idx}"
                        params.append(json.dumps(decision.adjusted_dimension_scores))

                    update_query += " WHERE id = $1"
                    await conn.execute(update_query, *params)

                return True

    async def get_review_stats(self) -> dict:
        """Get statistics on the review queue."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT
                    COUNT(*) FILTER (WHERE status = 'pending') as pending,
                    COUNT(*) FILTER (WHERE status = 'in_review') as in_review,
                    COUNT(*) FILTER (WHERE status = 'approved') as approved,
                    COUNT(*) FILTER (WHERE status = 'rejected') as rejected,
                    COUNT(*) FILTER (WHERE status = 'needs_revision') as needs_revision
                FROM calibration_review_queue
            """)

            verified_count = await conn.fetchval("""
                SELECT COUNT(*) FROM calibration_examples WHERE is_verified = true
            """)

            return {
                "pending": stats["pending"],
                "in_review": stats["in_review"],
                "approved": stats["approved"],
                "rejected": stats["rejected"],
                "needs_revision": stats["needs_revision"],
                "total_verified": verified_count,
            }

    async def get_verified_count_by_context(self) -> list[dict]:
        """Get count of verified examples by sector/role/level."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT
                    sector_slug,
                    role_slug,
                    level_slug,
                    question_category,
                    COUNT(*) as verified_count,
                    AVG(expert_overall_score) as avg_score
                FROM calibration_examples
                WHERE is_verified = true AND is_active = true
                GROUP BY sector_slug, role_slug, level_slug, question_category
                ORDER BY sector_slug, role_slug, level_slug, question_category
            """)

            return [dict(row) for row in rows]

    async def close(self):
        """Close the connection pool."""
        if self._pool:
            await self._pool.close()


class InteractiveReviewCLI:
    """Interactive CLI for reviewing calibration examples."""

    def __init__(self, review_system: CalibrationReviewSystem, reviewer_id: str):
        self.review_system = review_system
        self.reviewer_id = reviewer_id

    async def run(self):
        """Run the interactive review CLI."""
        print("=" * 60)
        print("CALIBRATION EXAMPLE REVIEW CLI")
        print("=" * 60)
        print(f"Reviewer: {self.reviewer_id}")

        # Show stats
        stats = await self.review_system.get_review_stats()
        print(f"\nQueue Status:")
        print(f"  Pending: {stats['pending']}")
        print(f"  In Review: {stats['in_review']}")
        print(f"  Approved: {stats['approved']}")
        print(f"  Rejected: {stats['rejected']}")
        print(f"  Total Verified: {stats['total_verified']}")

        while True:
            print("\n" + "-" * 40)
            print("Options:")
            print("  1. Review next pending example")
            print("  2. View stats by context")
            print("  3. Exit")

            choice = input("\nEnter choice: ").strip()

            if choice == "1":
                await self._review_next()
            elif choice == "2":
                await self._show_context_stats()
            elif choice == "3":
                print("Exiting...")
                break
            else:
                print("Invalid choice")

    async def _review_next(self):
        """Review the next pending example."""
        items = await self.review_system.get_pending_reviews(limit=1)

        if not items:
            print("\nNo pending examples to review!")
            return

        item = items[0]

        # Claim the example
        claimed = await self.review_system.claim_for_review(item.queue_id, self.reviewer_id)
        if not claimed:
            print("Failed to claim example (may have been claimed by another reviewer)")
            return

        # Display the example
        print("\n" + "=" * 60)
        print(f"REVIEWING: {item.sector_slug}/{item.role_slug}/{item.level_slug}")
        print(f"Category: {item.question_category}")
        print("=" * 60)

        print(f"\n📝 QUESTION:\n{item.question_text}")

        print(f"\n💬 RESPONSE:\n{item.response_text}")

        print(f"\n📊 LLM SCORES:")
        print(f"  Overall: {item.original_overall_score}/5")
        if isinstance(item.original_dimension_scores, list):
            for dim in item.original_dimension_scores:
                print(f"  {dim.get('dimension_slug', 'unknown')}: {dim.get('score', '?')}/5")
                print(f"    Evidence: {dim.get('evidence', '')[:100]}...")

        # Get reviewer decision
        print("\n" + "-" * 40)
        print("Your decision:")
        print("  a = Approve (scores are correct)")
        print("  r = Reject (bad example)")
        print("  m = Modify scores then approve")
        print("  s = Skip (return to queue)")

        decision = input("\nEnter decision: ").strip().lower()

        if decision == "s":
            # Return to queue
            pool = await self.review_system._get_pool()
            async with pool.acquire() as conn:
                await conn.execute("""
                    UPDATE calibration_review_queue
                    SET status = 'pending', assigned_to = NULL, assigned_at = NULL
                    WHERE id = $1
                """, item.queue_id)
            print("Returned to queue.")
            return

        if decision == "a":
            # Approve as-is
            review_decision = ReviewDecision(
                example_id=item.example_id,
                reviewer_id=self.reviewer_id,
                status=ReviewStatus.APPROVED,
                reviewer_notes=input("Notes (optional): ").strip() or "Approved by reviewer",
            )

        elif decision == "r":
            # Reject
            reason = input("Rejection reason: ").strip()
            review_decision = ReviewDecision(
                example_id=item.example_id,
                reviewer_id=self.reviewer_id,
                status=ReviewStatus.REJECTED,
                rejection_reason=reason,
                reviewer_notes=reason,
            )

        elif decision == "m":
            # Modify scores
            print("\nEnter adjusted scores (press Enter to keep original):")
            adjusted_overall = input(f"Overall score [{item.original_overall_score}]: ").strip()
            adjusted_overall = float(adjusted_overall) if adjusted_overall else None

            notes = input("Notes: ").strip()

            review_decision = ReviewDecision(
                example_id=item.example_id,
                reviewer_id=self.reviewer_id,
                status=ReviewStatus.APPROVED,
                adjusted_overall_score=adjusted_overall,
                reviewer_notes=notes or "Scores adjusted by reviewer",
            )

        else:
            print("Invalid decision")
            return

        # Submit the review
        success = await self.review_system.submit_review(review_decision)
        if success:
            print(f"\n✅ Review submitted: {review_decision.status.value}")
        else:
            print("\n❌ Failed to submit review")

    async def _show_context_stats(self):
        """Show verified example counts by context."""
        stats = await self.review_system.get_verified_count_by_context()

        if not stats:
            print("\nNo verified examples yet.")
            return

        print("\nVerified Examples by Context:")
        print("-" * 60)
        print(f"{'Sector':<12} {'Role':<18} {'Level':<8} {'Category':<12} {'Count':<6} {'Avg Score':<8}")
        print("-" * 60)

        for row in stats:
            print(f"{row['sector_slug']:<12} {row['role_slug']:<18} {row['level_slug']:<8} "
                  f"{row['question_category']:<12} {row['verified_count']:<6} {row['avg_score']:.1f}")


async def main():
    """Run the interactive review CLI."""
    import sys

    reviewer_id = input("Enter your reviewer ID: ").strip() or "reviewer_1"

    review_system = CalibrationReviewSystem()
    cli = InteractiveReviewCLI(review_system, reviewer_id)

    try:
        await cli.run()
    finally:
        await review_system.close()


if __name__ == "__main__":
    asyncio.run(main())
