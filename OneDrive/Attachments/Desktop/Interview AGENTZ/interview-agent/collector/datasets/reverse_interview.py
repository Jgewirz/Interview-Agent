"""
Reverse Interview Questions Loader
Questions candidates should ask interviewers
"""

from dataclasses import dataclass, field
from typing import Optional
import asyncio


@dataclass
class ReverseQuestion:
    """Question a candidate asks the interviewer"""
    question: str
    category: str  # role, team, culture, technical, growth, company
    why_ask: str  # Why this question is valuable
    what_to_listen_for: list[str] = field(default_factory=list)
    red_flags: list[str] = field(default_factory=list)
    good_for: list[str] = field(default_factory=list)  # job roles/levels
    source: str = ''


class ReverseInterviewLoader:
    """
    Loads questions candidates should ask during interviews
    Based on reverse-interview patterns and best practices
    """

    REVERSE_QUESTIONS = {
        'role': [
            {
                'question': 'What does a typical day or week look like in this role?',
                'why_ask': 'Understand the actual work vs. job description',
                'what_to_listen_for': ['Balance of meetings vs. focused work', 'Variety of tasks', 'Autonomy level'],
                'red_flags': ['Vague answers', 'Excessive meetings', 'Constantly shifting priorities'],
                'good_for': ['all']
            },
            {
                'question': 'What are the biggest challenges someone in this role would face in the first 90 days?',
                'why_ask': 'Set realistic expectations and prepare',
                'what_to_listen_for': ['Specific challenges', 'Support available', 'Learning curve'],
                'red_flags': ['Unrealistic expectations', 'No onboarding plan', 'Sink or swim mentality'],
                'good_for': ['all']
            },
            {
                'question': 'How is success measured in this role?',
                'why_ask': 'Understand how you\'ll be evaluated',
                'what_to_listen_for': ['Clear metrics', 'Reasonable expectations', 'Alignment with company goals'],
                'red_flags': ['No clear metrics', 'Moving goalposts', 'Only subjective measures'],
                'good_for': ['all']
            },
            {
                'question': 'What happened to the last person in this role?',
                'why_ask': 'Understand turnover and growth opportunities',
                'what_to_listen_for': ['Promotion', 'Growth', 'Tenure'],
                'red_flags': ['High turnover', 'Evasive answer', 'Fired or burnt out'],
                'good_for': ['mid', 'senior']
            },
            {
                'question': 'What does the career path look like for this role?',
                'why_ask': 'Understand growth opportunities',
                'what_to_listen_for': ['Clear progression', 'Examples of growth', 'Timeline'],
                'red_flags': ['No path', 'Flat structure with no mobility', 'Vague promises'],
                'good_for': ['junior', 'mid']
            },
        ],

        'team': [
            {
                'question': 'Can you tell me about the team I\'d be working with?',
                'why_ask': 'Understand team dynamics and composition',
                'what_to_listen_for': ['Team size', 'Skill mix', 'Collaboration style', 'Tenure'],
                'red_flags': ['High turnover', 'Unclear structure', 'Dysfunction hints'],
                'good_for': ['all']
            },
            {
                'question': 'How does the team handle disagreements or conflicts?',
                'why_ask': 'Assess psychological safety and culture',
                'what_to_listen_for': ['Open discussion', 'Respect for dissent', 'Resolution process'],
                'red_flags': ['Conflict avoidance', 'Toxic dynamics', 'Top-down decisions only'],
                'good_for': ['all']
            },
            {
                'question': 'What\'s the team\'s approach to code reviews / design reviews?',
                'why_ask': 'Understand quality standards and collaboration',
                'what_to_listen_for': ['Constructive feedback', 'Learning culture', 'Reasonable process'],
                'red_flags': ['No reviews', 'Harsh or personal feedback', 'Rubber stamping'],
                'good_for': ['software_eng', 'senior']
            },
            {
                'question': 'How does the team balance new features vs. technical debt?',
                'why_ask': 'Assess engineering culture and sustainability',
                'what_to_listen_for': ['Dedicated time for tech debt', 'Engineering input on priorities'],
                'red_flags': ['Features only', 'Massive tech debt', 'No agency for engineers'],
                'good_for': ['software_eng', 'senior', 'staff']
            },
        ],

        'culture': [
            {
                'question': 'What do you enjoy most about working here?',
                'why_ask': 'Get authentic perspective on culture',
                'what_to_listen_for': ['Genuine enthusiasm', 'Specific examples', 'Alignment with your values'],
                'red_flags': ['Generic answers', 'Hesitation', 'Can\'t think of anything'],
                'good_for': ['all']
            },
            {
                'question': 'What\'s something you wish you knew before joining?',
                'why_ask': 'Get honest perspective on challenges',
                'what_to_listen_for': ['Honest reflection', 'Constructive feedback', 'Growth areas'],
                'red_flags': ['Unwilling to share', 'Completely positive', 'Major regrets'],
                'good_for': ['all']
            },
            {
                'question': 'How does the company support work-life balance?',
                'why_ask': 'Understand expectations around hours and flexibility',
                'what_to_listen_for': ['Flexible policies', 'Actual practice', 'Manager support'],
                'red_flags': ['Unlimited PTO nobody takes', 'Always-on culture', 'Burnout stories'],
                'good_for': ['all']
            },
            {
                'question': 'How does the company handle mistakes or failures?',
                'why_ask': 'Assess blame culture vs. learning culture',
                'what_to_listen_for': ['Blameless postmortems', 'Learning focus', 'Psychological safety'],
                'red_flags': ['Blame culture', 'Fear of failure', 'Hiding mistakes'],
                'good_for': ['all']
            },
            {
                'question': 'What\'s the company\'s approach to diversity and inclusion?',
                'why_ask': 'Assess commitment to D&I',
                'what_to_listen_for': ['Concrete initiatives', 'Representation data', 'Leadership commitment'],
                'red_flags': ['Performative only', 'Dismissive', 'No data or initiatives'],
                'good_for': ['all']
            },
        ],

        'technical': [
            {
                'question': 'What\'s your tech stack and why did you choose it?',
                'why_ask': 'Assess technical decision-making and modernity',
                'what_to_listen_for': ['Thoughtful choices', 'Willingness to evolve', 'Modern practices'],
                'red_flags': ['Legacy lock-in', 'No rationale', 'Resistance to change'],
                'good_for': ['software_eng', 'devops']
            },
            {
                'question': 'How do you approach testing and quality assurance?',
                'why_ask': 'Understand quality culture',
                'what_to_listen_for': ['Testing strategy', 'CI/CD', 'Quality ownership'],
                'red_flags': ['No testing', 'QA as gatekeeper only', 'Ship and pray'],
                'good_for': ['software_eng', 'qa']
            },
            {
                'question': 'What does your deployment process look like?',
                'why_ask': 'Assess DevOps maturity',
                'what_to_listen_for': ['CI/CD', 'Deployment frequency', 'Rollback capability'],
                'red_flags': ['Manual deployments', 'Infrequent releases', 'High failure rate'],
                'good_for': ['software_eng', 'devops']
            },
            {
                'question': 'How do you handle on-call and incidents?',
                'why_ask': 'Understand operational burden',
                'what_to_listen_for': ['Rotation fairness', 'Compensation', 'Incident frequency'],
                'red_flags': ['Burnout risk', 'No compensation', 'Frequent pages'],
                'good_for': ['software_eng', 'devops', 'sre']
            },
            {
                'question': 'What\'s the biggest technical challenge the team is facing?',
                'why_ask': 'Understand interesting problems and pain points',
                'what_to_listen_for': ['Interesting problems', 'Scale challenges', 'Innovation opportunities'],
                'red_flags': ['No interesting problems', 'Ignored tech debt', 'Boring work'],
                'good_for': ['software_eng', 'senior', 'staff']
            },
        ],

        'growth': [
            {
                'question': 'What learning and development opportunities are available?',
                'why_ask': 'Assess investment in employee growth',
                'what_to_listen_for': ['Training budget', 'Conference attendance', 'Internal mobility'],
                'red_flags': ['No budget', 'No time allowed', 'Learn on your own time'],
                'good_for': ['junior', 'mid']
            },
            {
                'question': 'How do you give feedback and conduct performance reviews?',
                'why_ask': 'Understand feedback culture',
                'what_to_listen_for': ['Regular feedback', 'Clear criteria', 'Development focus'],
                'red_flags': ['Annual only', 'No criteria', 'Punitive focus'],
                'good_for': ['all']
            },
            {
                'question': 'Can you give an example of someone who grew significantly in this role?',
                'why_ask': 'Verify growth opportunities are real',
                'what_to_listen_for': ['Specific examples', 'Recent cases', 'Various paths'],
                'red_flags': ['No examples', 'Only founders/early employees', 'Years ago'],
                'good_for': ['junior', 'mid']
            },
        ],

        'company': [
            {
                'question': 'What\'s the company\'s biggest priority right now?',
                'why_ask': 'Understand strategic focus and alignment',
                'what_to_listen_for': ['Clear priorities', 'How role contributes', 'Realistic goals'],
                'red_flags': ['Unclear strategy', 'Everything is priority', 'Disconnected from role'],
                'good_for': ['all']
            },
            {
                'question': 'How does the company make money and what\'s the path to profitability?',
                'why_ask': 'Assess financial health and sustainability',
                'what_to_listen_for': ['Clear business model', 'Runway', 'Growth metrics'],
                'red_flags': ['Unclear model', 'Burning cash', 'Unrealistic projections'],
                'good_for': ['all']
            },
            {
                'question': 'What are the company\'s biggest risks or challenges?',
                'why_ask': 'Get honest assessment of challenges',
                'what_to_listen_for': ['Self-awareness', 'Plans to address', 'Realistic view'],
                'red_flags': ['Denial', 'No challenges mentioned', 'Major unaddressed risks'],
                'good_for': ['senior', 'staff', 'manager']
            },
        ],

        'process': [
            {
                'question': 'What are the next steps in the interview process?',
                'why_ask': 'Practical planning',
                'what_to_listen_for': ['Clear timeline', 'Who you\'ll meet', 'Decision process'],
                'red_flags': ['Unclear process', 'Very long timeline', 'No timeline'],
                'good_for': ['all']
            },
            {
                'question': 'Is there anything about my background that concerns you?',
                'why_ask': 'Address concerns directly',
                'what_to_listen_for': ['Honest feedback', 'Opportunity to address', 'Fair assessment'],
                'red_flags': ['Dismissive', 'Unfair criteria'],
                'good_for': ['all']
            },
        ],
    }

    def __init__(self):
        self.questions = []

    async def load_all(self) -> list[ReverseQuestion]:
        """Load all reverse interview questions"""
        all_questions = []

        for category, questions in self.REVERSE_QUESTIONS.items():
            for q in questions:
                all_questions.append(ReverseQuestion(
                    question=q['question'],
                    category=category,
                    why_ask=q['why_ask'],
                    what_to_listen_for=q.get('what_to_listen_for', []),
                    red_flags=q.get('red_flags', []),
                    good_for=q.get('good_for', ['all']),
                    source=f'reverse_interview:{category}'
                ))

        print(f"[ReverseInterviewLoader] Loaded {len(all_questions)} reverse questions")
        return all_questions


# Test
if __name__ == "__main__":
    async def test():
        loader = ReverseInterviewLoader()
        questions = await loader.load_all()
        print(f"\nLoaded {len(questions)} questions")

        by_cat = {}
        for q in questions:
            by_cat[q.category] = by_cat.get(q.category, 0) + 1

        print("\nBy category:")
        for cat, count in sorted(by_cat.items()):
            print(f"  {cat}: {count}")

    asyncio.run(test())
