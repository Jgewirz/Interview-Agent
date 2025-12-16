"""
Run the Interview Transcript Collection Agent
Collects mock interview transcripts and learns interview structure patterns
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
    print("  INTERVIEW TRANSCRIPT COLLECTION AGENT")
    print("  Learning interview structure patterns...")
    print("=" * 60)

    agent = InterviewCollectionAgent()

    # Run transcript collection only
    # Set include_youtube=True to also collect from YouTube mock interviews
    stats = await agent.run_transcript_collection(include_youtube=False)

    print("\n[DONE] Transcript collection complete!")
    print(f"Total transcripts: {stats['db_stats']['transcripts']}")
    print(f"Interview patterns: {stats['db_stats']['patterns']}")
    print(f"Interviewer phrases: {stats['db_stats']['phrases']}")

    return stats


if __name__ == "__main__":
    asyncio.run(main())
