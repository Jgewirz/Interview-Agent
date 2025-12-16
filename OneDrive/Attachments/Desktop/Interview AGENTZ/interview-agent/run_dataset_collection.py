"""
Run Comprehensive Dataset Collection
Collects interview questions and patterns from all curated sources
"""

import sys
import asyncio

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Add the project root to path
sys.path.insert(0, '.')

from collector.datasets.dataset_orchestrator import DatasetOrchestrator


async def main():
    print("=" * 60)
    print("  COMPREHENSIVE DATASET COLLECTION")
    print("  Loading curated interview questions and patterns...")
    print("=" * 60)

    orchestrator = DatasetOrchestrator()
    stats = await orchestrator.run_full_collection()

    print("\n[DONE] Dataset collection complete!")

    # Summary
    total_loaded = sum(stats['loaded'].values())
    total_inserted = sum(stats['inserted'].values())

    print(f"\nTotal questions loaded: {total_loaded}")
    print(f"Total questions inserted: {total_inserted}")
    print(f"Errors: {stats['errors']}")

    return stats


if __name__ == "__main__":
    asyncio.run(main())
