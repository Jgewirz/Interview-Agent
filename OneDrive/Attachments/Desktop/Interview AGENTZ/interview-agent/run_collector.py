"""
Run the Interview Question Collection Agent
Collects questions from all sources and populates the database
"""

import sys
import asyncio

# Fix Windows console encoding
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

# Add the project root to path
sys.path.insert(0, '.')

from collector.agent import InterviewCollectionAgent


async def main():
    print("=" * 60)
    print("  INTERVIEW QUESTION COLLECTION AGENT")
    print("  Populating database from multiple sources...")
    print("=" * 60)

    agent = InterviewCollectionAgent()

    # Run full collection
    # Set include_youtube=True to also scrape YouTube transcripts
    stats = await agent.run_full_collection(include_youtube=False)

    print("\n[DONE] Collection complete!")
    print(f"Total questions in database: {stats['db_stats']['total']}")

    return stats


if __name__ == "__main__":
    asyncio.run(main())
