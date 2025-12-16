"""
Question Answering Dataset Loader
Loads QA patterns from SQuAD, CoQA, HotpotQA-style datasets
for interview answer evaluation patterns
"""

from dataclasses import dataclass, field
from typing import Optional
import asyncio


@dataclass
class QAPair:
    """Question-Answer pair with metadata"""
    question: str
    answer: str
    context: Optional[str] = None
    answer_start: Optional[int] = None
    is_impossible: bool = False
    follow_up: Optional[str] = None
    source: str = ''


class QADatasetLoader:
    """
    Loads QA dataset patterns useful for:
    - Understanding answer formats and structures
    - Multi-hop reasoning patterns
    - Conversational QA flows
    """

    # Curated interview-relevant QA patterns (structured like SQuAD/CoQA)
    INTERVIEW_QA_PATTERNS = [
        # Technical context-based questions
        {
            'context': 'The candidate implemented a distributed caching system using Redis clusters with consistent hashing for key distribution. The system handled 100,000 requests per second at peak with 99.9% availability. They used read replicas for scaling reads and implemented a circuit breaker pattern for fault tolerance.',
            'questions': [
                {'q': 'What caching technology did the candidate use?', 'a': 'Redis clusters'},
                {'q': 'How did they distribute keys?', 'a': 'consistent hashing'},
                {'q': 'What was the peak throughput?', 'a': '100,000 requests per second'},
                {'q': 'How did they achieve fault tolerance?', 'a': 'circuit breaker pattern'},
            ],
            'type': 'technical_achievement'
        },
        {
            'context': 'The team was struggling with deployment frequency, averaging only 2 releases per month with a 30% failure rate. The candidate introduced CI/CD pipelines with automated testing, reducing deployment time from 4 hours to 20 minutes. After 6 months, they achieved daily deployments with a failure rate under 5%.',
            'questions': [
                {'q': 'What was the initial deployment frequency?', 'a': '2 releases per month'},
                {'q': 'What was the initial failure rate?', 'a': '30%'},
                {'q': 'What solution did they implement?', 'a': 'CI/CD pipelines with automated testing'},
                {'q': 'What was the final failure rate?', 'a': 'under 5%'},
            ],
            'type': 'process_improvement'
        },

        # Behavioral context-based questions
        {
            'context': 'During the product launch, two senior engineers disagreed about the database architecture. One advocated for PostgreSQL for its ACID compliance, while the other pushed for MongoDB for schema flexibility. The candidate facilitated a design review meeting, created a decision matrix weighing factors like query patterns, scalability needs, and team expertise. They ultimately chose PostgreSQL with a document store for specific use cases.',
            'questions': [
                {'q': 'What was the core disagreement about?', 'a': 'database architecture'},
                {'q': 'What did one engineer advocate for?', 'a': 'PostgreSQL for its ACID compliance'},
                {'q': 'How did the candidate facilitate resolution?', 'a': 'design review meeting with a decision matrix'},
                {'q': 'What was the final decision?', 'a': 'PostgreSQL with a document store for specific use cases'},
            ],
            'type': 'conflict_resolution'
        },
        {
            'context': 'The candidate noticed that customer churn had increased by 15% over the previous quarter. Without being asked, they analyzed support tickets and user behavior data, identifying that a recent UI change had made a key feature 40% harder to discover. They presented findings to the product team and proposed a solution. The fix reduced churn by 12% within 6 weeks.',
            'questions': [
                {'q': 'What problem did the candidate identify?', 'a': 'customer churn had increased by 15%'},
                {'q': 'What was the root cause?', 'a': 'a UI change made a key feature 40% harder to discover'},
                {'q': 'Did anyone ask them to investigate?', 'a': 'No, without being asked'},
                {'q': 'What was the result of their fix?', 'a': 'reduced churn by 12% within 6 weeks'},
            ],
            'type': 'initiative'
        },
    ]

    # Multi-hop reasoning patterns (like HotpotQA)
    MULTI_HOP_PATTERNS = [
        {
            'context_1': 'Project Alpha used a microservices architecture with 12 services. The payment service was written in Go and handled credit card processing.',
            'context_2': 'The payment service had a 99.99% uptime SLA and processed an average of $2M in transactions daily. It used Stripe as the payment processor.',
            'question': 'What language was the service that processes $2M daily written in?',
            'answer': 'Go',
            'reasoning': 'The payment service processes $2M daily (from context 2) and was written in Go (from context 1)',
            'type': 'multi_hop'
        },
        {
            'context_1': 'Sarah led the mobile team which consisted of 5 iOS and 3 Android developers. They released updates every two weeks.',
            'context_2': 'The mobile team\'s latest release reduced app crash rate by 60% and improved load time by 2 seconds.',
            'question': 'How many developers worked on the release that reduced crash rate by 60%?',
            'answer': '8 developers (5 iOS + 3 Android)',
            'reasoning': 'Sarah\'s mobile team (8 developers from context 1) made the release with 60% crash reduction (from context 2)',
            'type': 'multi_hop'
        },
    ]

    # Conversational QA patterns (like CoQA)
    CONVERSATIONAL_QA = [
        {
            'title': 'Project Leadership Discussion',
            'turns': [
                {'q': 'Tell me about the biggest project you\'ve led.', 'a': 'I led the migration of our monolith to microservices at XYZ Corp. It was an 18-month initiative involving 15 engineers.'},
                {'q': 'How many services did you end up with?', 'a': '23 services, each owned by a specific team.'},
                {'q': 'What was the biggest challenge?', 'a': 'Data consistency across services. We had to implement the saga pattern for distributed transactions.'},
                {'q': 'Did you consider other patterns?', 'a': 'Yes, we evaluated two-phase commit but rejected it due to performance concerns and tight coupling.'},
                {'q': 'What would you do differently?', 'a': 'I would have invested more in observability from the start. We added comprehensive tracing later, which would have helped debug issues earlier.'},
            ]
        },
        {
            'title': 'Conflict Resolution Discussion',
            'turns': [
                {'q': 'Tell me about a disagreement with a colleague.', 'a': 'I disagreed with our tech lead about using Kubernetes for a simple application.'},
                {'q': 'What was their position?', 'a': 'They wanted K8s for consistency with other projects, even though our app was a simple CRUD service.'},
                {'q': 'How did you handle it?', 'a': 'I prepared a comparison showing operational complexity vs. benefits, and proposed we revisit K8s when we actually needed to scale.'},
                {'q': 'What happened?', 'a': 'They agreed to start simpler. A year later, when we did need to scale, the migration to K8s was straightforward.'},
                {'q': 'What did you learn?', 'a': 'Data-driven arguments work better than opinions, and being proven right later matters less than collaborating well.'},
            ]
        },
    ]

    def __init__(self):
        self.patterns = []

    async def load_all(self) -> dict:
        """Load all QA patterns"""
        return {
            'interview_qa': self._load_interview_qa(),
            'multi_hop': self._load_multi_hop(),
            'conversational': self._load_conversational(),
        }

    def _load_interview_qa(self) -> list[QAPair]:
        """Load interview context-based QA patterns"""
        pairs = []
        for pattern in self.INTERVIEW_QA_PATTERNS:
            context = pattern['context']
            for qa in pattern['questions']:
                pairs.append(QAPair(
                    question=qa['q'],
                    answer=qa['a'],
                    context=context,
                    source=f"qa_pattern:{pattern['type']}"
                ))
        return pairs

    def _load_multi_hop(self) -> list[dict]:
        """Load multi-hop reasoning patterns"""
        return self.MULTI_HOP_PATTERNS

    def _load_conversational(self) -> list[dict]:
        """Load conversational QA patterns"""
        return self.CONVERSATIONAL_QA


# Test
if __name__ == "__main__":
    async def test():
        loader = QADatasetLoader()
        data = await loader.load_all()
        print(f"Interview QA pairs: {len(data['interview_qa'])}")
        print(f"Multi-hop patterns: {len(data['multi_hop'])}")
        print(f"Conversational flows: {len(data['conversational'])}")

    asyncio.run(test())
