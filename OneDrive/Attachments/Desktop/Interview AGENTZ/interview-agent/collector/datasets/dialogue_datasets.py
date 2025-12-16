"""
Dialogue Dataset Loader
Interview dialogue patterns inspired by MultiWOZ and conversational datasets
"""

from dataclasses import dataclass, field
from typing import Optional
import asyncio


@dataclass
class DialogueTurn:
    """Single turn in a dialogue"""
    speaker: str  # 'interviewer' or 'candidate'
    utterance: str
    intent: Optional[str] = None  # question, answer, clarification, transition
    slot_values: dict = field(default_factory=dict)


@dataclass
class InterviewDialogue:
    """Complete interview dialogue with metadata"""
    dialogue_id: str
    domain: str  # technical, behavioral, situational
    turns: list[DialogueTurn] = field(default_factory=list)
    job_role: Optional[str] = None
    level: Optional[str] = None
    outcome: Optional[str] = None  # pass, fail, borderline


class DialogueDatasetLoader:
    """
    Loads interview dialogue patterns for:
    - Multi-turn conversation flows
    - Intent recognition in interviews
    - Response generation training
    """

    # Full interview dialogues with annotations
    INTERVIEW_DIALOGUES = [
        {
            'id': 'swe_behavioral_001',
            'domain': 'behavioral',
            'job_role': 'software_eng',
            'level': 'senior',
            'turns': [
                {'speaker': 'interviewer', 'utterance': "Thanks for joining. I'd like to start with a behavioral question. Tell me about a time you led a technical project that faced significant challenges.", 'intent': 'open_question'},
                {'speaker': 'candidate', 'utterance': "Sure. Last year I led the migration of our payment system from a monolith to microservices. We had about 50 million transactions per month going through the system.", 'intent': 'situation'},
                {'speaker': 'interviewer', 'utterance': "That sounds complex. What were the main challenges you faced?", 'intent': 'probe'},
                {'speaker': 'candidate', 'utterance': "The biggest challenge was maintaining zero downtime during the migration. We couldn't afford any transaction failures. We also had to coordinate across 4 different teams.", 'intent': 'task'},
                {'speaker': 'interviewer', 'utterance': "How did you approach the coordination across teams?", 'intent': 'probe'},
                {'speaker': 'candidate', 'utterance': "I set up weekly sync meetings and created a shared Confluence space for documentation. I also implemented a strangler fig pattern so we could migrate incrementally rather than doing a big bang release.", 'intent': 'action'},
                {'speaker': 'interviewer', 'utterance': "Interesting approach. What was the outcome?", 'intent': 'result_probe'},
                {'speaker': 'candidate', 'utterance': "We completed the migration in 6 months with zero production incidents. Transaction processing time actually improved by 40%, and we reduced infrastructure costs by 30% due to better resource utilization.", 'intent': 'result'},
                {'speaker': 'interviewer', 'utterance': "Great results. What would you do differently if you had to do it again?", 'intent': 'reflection'},
                {'speaker': 'candidate', 'utterance': "I'd invest more upfront in automated integration tests between services. We added those later, but having them from the start would have given us more confidence during the migration.", 'intent': 'reflection_answer'},
            ],
            'outcome': 'pass'
        },
        {
            'id': 'swe_technical_001',
            'domain': 'technical',
            'job_role': 'software_eng',
            'level': 'mid',
            'turns': [
                {'speaker': 'interviewer', 'utterance': "Let's do a technical question. How would you design a URL shortener like bit.ly?", 'intent': 'system_design_open'},
                {'speaker': 'candidate', 'utterance': "Before I start, can I ask a few clarifying questions?", 'intent': 'clarification_request'},
                {'speaker': 'interviewer', 'utterance': "Of course, go ahead.", 'intent': 'acknowledge'},
                {'speaker': 'candidate', 'utterance': "What's the expected scale - how many URLs do we need to shorten per day? And do we need analytics on link clicks?", 'intent': 'requirements_gathering'},
                {'speaker': 'interviewer', 'utterance': "Let's say 100 million new URLs per day, and yes, basic click analytics would be good.", 'intent': 'requirements_answer'},
                {'speaker': 'candidate', 'utterance': "Got it. So at a high level, I'd have an API gateway, a shortening service, a redirect service, and an analytics service. For storage, I'd use a NoSQL database like DynamoDB for the URL mappings since it's mostly key-value lookups.", 'intent': 'high_level_design'},
                {'speaker': 'interviewer', 'utterance': "How would you generate the short URL codes?", 'intent': 'deep_dive'},
                {'speaker': 'candidate', 'utterance': "I'd use base62 encoding of a unique ID. We could use a distributed ID generator like Twitter's Snowflake to avoid collisions. With 7 characters, we'd have about 3.5 trillion possible combinations.", 'intent': 'technical_detail'},
                {'speaker': 'interviewer', 'utterance': "What about caching?", 'intent': 'probe'},
                {'speaker': 'candidate', 'utterance': "I'd put Redis in front of the database. Popular URLs follow a power law distribution - a small percentage get most of the traffic. With an LRU cache, we could serve 80-90% of redirects from cache.", 'intent': 'technical_detail'},
            ],
            'outcome': 'pass'
        },
        {
            'id': 'pm_situational_001',
            'domain': 'situational',
            'job_role': 'pm',
            'level': 'mid',
            'turns': [
                {'speaker': 'interviewer', 'utterance': "Here's a product sense question: How would you improve Instagram Stories?", 'intent': 'product_question'},
                {'speaker': 'candidate', 'utterance': "Great question. Let me structure my thinking. First, I want to understand the goal - are we optimizing for user engagement, creator monetization, or something else?", 'intent': 'clarification_request'},
                {'speaker': 'interviewer', 'utterance': "Focus on increasing daily active users who post stories.", 'intent': 'goal_clarification'},
                {'speaker': 'candidate', 'utterance': "Got it. So our goal is to convert more users from story viewers to story creators. Let me think about what barriers prevent users from posting.", 'intent': 'problem_framing'},
                {'speaker': 'interviewer', 'utterance': "What barriers have you identified?", 'intent': 'probe'},
                {'speaker': 'candidate', 'utterance': "Three main ones: creation effort - it takes time to make a good story; social anxiety - fear of judgment; and lack of inspiration - not knowing what to post. I'd prioritize reducing creation effort as it affects the most users.", 'intent': 'analysis'},
                {'speaker': 'interviewer', 'utterance': "What solution would you propose?", 'intent': 'solution_request'},
                {'speaker': 'candidate', 'utterance': "I'd create an 'instant story' feature that automatically suggests a story based on your recent photos, location, and what friends are posting about. One-tap posting with smart defaults. We could A/B test this against the current flow.", 'intent': 'solution'},
                {'speaker': 'interviewer', 'utterance': "How would you measure success?", 'intent': 'metrics_question'},
                {'speaker': 'candidate', 'utterance': "Primary metric: percentage of DAUs who post a story. Secondary: time to first post, story completion rate, and quality signals like views and replies. We'd watch for negative signals like story deletion rates.", 'intent': 'metrics_answer'},
            ],
            'outcome': 'pass'
        },
        {
            'id': 'sdr_roleplay_001',
            'domain': 'situational',
            'job_role': 'sdr',
            'level': 'junior',
            'turns': [
                {'speaker': 'interviewer', 'utterance': "Let's do a roleplay. I'm a VP of Engineering at a mid-size tech company. You're cold calling me about your company's developer productivity tool. Go ahead.", 'intent': 'roleplay_setup'},
                {'speaker': 'candidate', 'utterance': "Hi, this is Alex from DevBoost. I'm reaching out to engineering leaders who are focused on improving their team's development velocity. Is that something you're thinking about?", 'intent': 'opening'},
                {'speaker': 'interviewer', 'utterance': "We're actually pretty happy with our current tooling. Thanks though.", 'intent': 'objection'},
                {'speaker': 'candidate', 'utterance': "I hear that a lot! Quick question though - when your developers are waiting for builds or tests to run, what does that typically cost you in terms of productivity?", 'intent': 'objection_handling'},
                {'speaker': 'interviewer', 'utterance': "I mean, builds take maybe 20 minutes. It's not terrible.", 'intent': 'soft_objection'},
                {'speaker': 'candidate', 'utterance': "20 minutes per build - that adds up. If your devs run 5 builds a day, that's almost 2 hours of context-switching per developer. We helped a similar-sized company reduce build times by 80%, and they saw a 15% increase in feature velocity. Would it be worth 15 minutes to see if we could do the same for you?", 'intent': 'value_proposition'},
                {'speaker': 'interviewer', 'utterance': "Hmm, that's interesting. But I don't have time this week.", 'intent': 'soft_objection'},
                {'speaker': 'candidate', 'utterance': "Totally understand. How about next Tuesday at 2pm? I can share a quick demo and some case studies from companies in your space.", 'intent': 'close_attempt'},
            ],
            'outcome': 'pass'
        },
    ]

    # Dialogue state tracking patterns (inspired by MultiWOZ)
    STATE_TRACKING_PATTERNS = [
        {
            'domain': 'behavioral_interview',
            'slots': ['competency', 'situation', 'task', 'action', 'result', 'learning'],
            'example_states': [
                {'turn': 1, 'state': {'competency': 'leadership', 'situation': 'mentioned', 'task': 'none', 'action': 'none', 'result': 'none'}},
                {'turn': 3, 'state': {'competency': 'leadership', 'situation': 'detailed', 'task': 'mentioned', 'action': 'none', 'result': 'none'}},
                {'turn': 5, 'state': {'competency': 'leadership', 'situation': 'detailed', 'task': 'detailed', 'action': 'detailed', 'result': 'none'}},
                {'turn': 7, 'state': {'competency': 'leadership', 'situation': 'detailed', 'task': 'detailed', 'action': 'detailed', 'result': 'quantified'}},
            ]
        },
        {
            'domain': 'technical_interview',
            'slots': ['topic', 'requirements', 'high_level_design', 'deep_dive', 'tradeoffs', 'scalability'],
            'example_states': [
                {'turn': 1, 'state': {'topic': 'system_design', 'requirements': 'none', 'high_level_design': 'none'}},
                {'turn': 3, 'state': {'topic': 'system_design', 'requirements': 'gathered', 'high_level_design': 'none'}},
                {'turn': 5, 'state': {'topic': 'system_design', 'requirements': 'gathered', 'high_level_design': 'complete', 'deep_dive': 'in_progress'}},
            ]
        },
    ]

    # Interviewer response templates
    INTERVIEWER_TEMPLATES = {
        'probe': [
            "Can you tell me more about {topic}?",
            "What specifically did you do when {situation}?",
            "How did you approach {challenge}?",
            "What was your thought process there?",
        ],
        'clarification': [
            "Just to make sure I understand, you're saying {summary}?",
            "When you say {term}, what do you mean specifically?",
            "Can you give me a concrete example of {concept}?",
        ],
        'transition': [
            "Great, let's move on to {next_topic}.",
            "Thanks for that. Now I'd like to ask about {next_topic}.",
            "That's helpful. Shifting gears a bit, {next_question}",
        ],
        'positive_signal': [
            "Interesting approach.",
            "That's a good point.",
            "I like how you thought about that.",
        ],
        'challenge': [
            "What if {constraint}?",
            "How would this change if {scenario}?",
            "What's the downside of that approach?",
        ],
    }

    def __init__(self):
        self.dialogues = []

    async def load_all(self) -> dict:
        """Load all dialogue patterns"""
        dialogues = self._load_dialogues()
        print(f"[DialogueLoader] Loaded {len(dialogues)} interview dialogues")

        return {
            'dialogues': dialogues,
            'state_tracking': self.STATE_TRACKING_PATTERNS,
            'interviewer_templates': self.INTERVIEWER_TEMPLATES,
        }

    def _load_dialogues(self) -> list[InterviewDialogue]:
        """Load interview dialogues"""
        dialogues = []
        for d in self.INTERVIEW_DIALOGUES:
            turns = [
                DialogueTurn(
                    speaker=t['speaker'],
                    utterance=t['utterance'],
                    intent=t.get('intent')
                )
                for t in d['turns']
            ]
            dialogues.append(InterviewDialogue(
                dialogue_id=d['id'],
                domain=d['domain'],
                turns=turns,
                job_role=d.get('job_role'),
                level=d.get('level'),
                outcome=d.get('outcome')
            ))
        return dialogues


# Test
if __name__ == "__main__":
    async def test():
        loader = DialogueDatasetLoader()
        data = await loader.load_all()
        print(f"Dialogues: {len(data['dialogues'])}")
        print(f"State patterns: {len(data['state_tracking'])}")
        print(f"Template categories: {len(data['interviewer_templates'])}")

    asyncio.run(test())
