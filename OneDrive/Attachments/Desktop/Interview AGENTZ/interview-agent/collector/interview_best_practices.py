"""
Interview Best Practices and Recovery Strategies
Based on HBR research and professional interview coaching
Provides guidance for the AI interviewer to help candidates improve
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BestPractice:
    """A best practice for interviews"""
    category: str
    title: str
    description: str
    do_tips: list
    dont_tips: list
    example: Optional[str] = None


@dataclass
class RecoveryStrategy:
    """Strategy for recovering from common interview mistakes"""
    situation: str
    description: str
    recovery_approach: str
    example_phrase: str


@dataclass
class CommonMistake:
    """Common interview mistake with detection and coaching"""
    mistake: str
    how_to_detect: str
    coaching_feedback: str
    improvement_suggestion: str


class InterviewBestPractices:
    """
    Best practices for interviews based on HBR research and professional standards
    Used to provide coaching feedback to candidates
    """

    # ===========================================
    # PREPARATION BEST PRACTICES
    # ===========================================
    PREPARATION = [
        BestPractice(
            category="Research",
            title="Know the Organization",
            description="Research the company's structure, culture, recent news, and industry trends",
            do_tips=[
                "Review company website, especially About, Mission, and Recent News",
                "Check LinkedIn for interviewer profiles and mutual connections",
                "Read recent press releases and news articles",
                "Understand their products/services and competitive landscape",
                "Know their values and how you align with them"
            ],
            dont_tips=[
                "Go in without any knowledge of the company",
                "Rely solely on the job description",
                "Assume you know enough from their reputation"
            ],
            example="I noticed your company recently launched X initiative, which aligns with my experience in..."
        ),
        BestPractice(
            category="Stories",
            title="Prepare 3-5 Core Stories",
            description="Have versatile stories ready that demonstrate key competencies",
            do_tips=[
                "Use STAR format (Situation, Task, Action, Result)",
                "Include stories showing both successes AND learning from failures",
                "Make stories specific with quantifiable results when possible",
                "Practice until they feel natural, not memorized",
                "Have stories that can be adapted to different questions"
            ],
            dont_tips=[
                "Only prepare success stories - failures show growth",
                "Memorize word-for-word scripts",
                "Use the same story for every question",
                "Tell stories without clear results or learnings"
            ]
        ),
        BestPractice(
            category="Practice",
            title="Rehearse Your Delivery",
            description="Practice your opening, stories, and responses out loud",
            do_tips=[
                "Practice your 30-second introduction",
                "Record yourself and review body language and tone",
                "Do mock interviews with friends or mentors",
                "Practice in the same format as the actual interview (video if virtual)",
                "Time your responses - aim for 1-2 minutes per story"
            ],
            dont_tips=[
                "Only practice in your head",
                "Skip practicing because you 'know' your stories",
                "Over-rehearse to the point of sounding robotic"
            ]
        ),
    ]

    # ===========================================
    # DURING INTERVIEW BEST PRACTICES
    # ===========================================
    DURING_INTERVIEW = [
        BestPractice(
            category="First Impression",
            title="Nail the First 30 Seconds",
            description="Research shows people form impressions in the first 30 seconds",
            do_tips=[
                "Arrive/log in 5-10 minutes early",
                "Have a warm, confident greeting ready",
                "Make eye contact and smile genuinely",
                "Project calm confidence through posture and voice",
                "Thank them for the opportunity"
            ],
            dont_tips=[
                "Apologize for being nervous",
                "Start with complaints (traffic, technical issues)",
                "Rush into the conversation without pleasantries",
                "Fidget or look around nervously"
            ],
            example="Thank you so much for taking the time to meet with me today. I've been looking forward to learning more about the role."
        ),
        BestPractice(
            category="Storytelling",
            title="Tell Compelling Stories",
            description="Use narrative structure to make your experiences memorable",
            do_tips=[
                "Start with a hook: 'Let me tell you about a time when...'",
                "Set the scene briefly but vividly",
                "Build tension with the challenge or obstacle",
                "Highlight YOUR specific actions (use 'I' not 'we')",
                "End with clear results and what you learned"
            ],
            dont_tips=[
                "Ramble without structure",
                "Get lost in unnecessary details",
                "Forget to explain what YOU specifically did",
                "End without a clear result or takeaway"
            ]
        ),
        BestPractice(
            category="Conversation",
            title="Make It a Conversation",
            description="Transform the interview from an interrogation into a dialogue",
            do_tips=[
                "Ask clarifying questions if needed",
                "Show genuine curiosity about the role and company",
                "Build on what the interviewer says ('Yes, and...')",
                "Read the room and adjust your approach",
                "Ask thoughtful questions throughout, not just at the end"
            ],
            dont_tips=[
                "Answer in monotone, one-directional responses",
                "Wait until 'do you have questions' to engage",
                "Ignore signals that the interviewer wants to move on",
                "Interrupt or talk over the interviewer"
            ]
        ),
        BestPractice(
            category="Adaptability",
            title="Be Ready to Improvise",
            description="Not every question can be anticipated - show flexibility",
            do_tips=[
                "It's okay to pause and think before answering",
                "Ask for clarification if you don't understand a question",
                "Adapt your prepared stories to unexpected questions",
                "If you don't have a perfect example, be honest and pivot"
            ],
            dont_tips=[
                "Panic if asked something unexpected",
                "Force an irrelevant story just because you prepared it",
                "Pretend to know something you don't"
            ],
            example="That's a great question. Let me take a moment to think... While I haven't faced that exact situation, I can share a related experience..."
        ),
    ]

    # ===========================================
    # RECOVERY STRATEGIES
    # ===========================================
    RECOVERY_STRATEGIES = [
        RecoveryStrategy(
            situation="Rambling Answer",
            description="You realize you've been talking too long and lost the thread",
            recovery_approach="Pause, briefly summarize your main point, and check in with the interviewer",
            example_phrase="Let me bring that back to the key point - [summarize in one sentence]. Does that answer your question, or would you like me to elaborate on a specific aspect?"
        ),
        RecoveryStrategy(
            situation="Mind Goes Blank",
            description="You can't think of an example or forgot what you were saying",
            recovery_approach="Acknowledge it briefly, ask for a moment, or ask to come back to it",
            example_phrase="I want to give you a thoughtful answer. Could I have a moment to think about the best example?... Actually, let me tell you about..."
        ),
        RecoveryStrategy(
            situation="Wrong Example",
            description="Mid-story you realize this example doesn't fit the question",
            recovery_approach="Pivot gracefully to a better example or highlight the relevant portion",
            example_phrase="Actually, I think a better example that more directly addresses your question would be..."
        ),
        RecoveryStrategy(
            situation="Tough Question About Resume Gap",
            description="Asked about employment gap, short tenure, or lack of experience",
            recovery_approach="Be honest but brief, then redirect to your strengths and potential",
            example_phrase="You're right, I don't have direct experience in X. However, [briefly explain]. What I bring is [relevant strength], and I'm confident I can [demonstrate potential]."
        ),
        RecoveryStrategy(
            situation="Stumbled on Technical Question",
            description="You don't know the answer to a technical question",
            recovery_approach="Be honest, share what you do know, explain how you'd find out",
            example_phrase="I'm not certain about that specific [technology/concept], but here's what I do know... And here's how I would approach finding the answer..."
        ),
        RecoveryStrategy(
            situation="Interviewer Seems Disengaged",
            description="Interviewer appears bored, checking phone, or not paying attention",
            recovery_approach="Shorten your answers, ask engaging questions, check in directly",
            example_phrase="Am I giving you the information you're looking for? I want to make sure I'm addressing what's most relevant to you."
        ),
        RecoveryStrategy(
            situation="Negative Emotion Surfaces",
            description="Started to speak negatively about previous employer or situation",
            recovery_approach="Catch yourself, reframe positively, focus on what you learned",
            example_phrase="What I mean to say is that it was a learning experience. The key thing I took away was..."
        ),
        RecoveryStrategy(
            situation="Asked Illegal/Inappropriate Question",
            description="Question about age, family, religion, etc.",
            recovery_approach="Redirect to job requirements without confrontation",
            example_phrase="I'm not sure I understand how that relates to the role, but I can assure you that I'm fully committed to and capable of [job requirement]."
        ),
    ]

    # ===========================================
    # COMMON MISTAKES AND COACHING
    # ===========================================
    COMMON_MISTAKES = [
        CommonMistake(
            mistake="Not Using 'I' Statements",
            how_to_detect="Candidate always says 'we' and never clearly states their personal contribution",
            coaching_feedback="In your answer, I heard a lot about what the team did, but I'm unclear on your specific role. Interviewers want to understand YOUR contribution.",
            improvement_suggestion="Try restructuring to: 'While the team worked on X, my specific responsibility was Y, and I personally did Z.'"
        ),
        CommonMistake(
            mistake="No Quantifiable Results",
            how_to_detect="Stories end without specific metrics or measurable outcomes",
            coaching_feedback="Your story was compelling, but it would be stronger with specific numbers. How much did you improve? By what percentage?",
            improvement_suggestion="Always try to quantify impact: 'increased by X%', 'saved $Y', 'reduced from A to B days', 'managed a team of N people'"
        ),
        CommonMistake(
            mistake="Answering a Different Question",
            how_to_detect="Response doesn't address what was actually asked",
            coaching_feedback="I notice your answer addressed X, but the question was about Y. It's important to directly answer what's asked.",
            improvement_suggestion="If you're unsure, it's okay to ask: 'Just to make sure I understand, you're asking about...?'"
        ),
        CommonMistake(
            mistake="Too Long / Rambling",
            how_to_detect="Answer exceeds 2-3 minutes without clear structure",
            coaching_feedback="Your answer had great content but was longer than ideal. Aim for 1-2 minutes for most behavioral questions.",
            improvement_suggestion="Structure with STAR: 15 seconds on Situation, 15 on Task, 60 on Action, 30 on Result. Then stop and check in."
        ),
        CommonMistake(
            mistake="Too Short / Lacking Detail",
            how_to_detect="One-sentence answers without elaboration",
            coaching_feedback="Your answer was too brief. Interviewers want to understand not just what you did, but how and why.",
            improvement_suggestion="Use STAR format to expand. Add specific details about your thought process and the impact of your actions."
        ),
        CommonMistake(
            mistake="All Successes, No Failures",
            how_to_detect="Every story is a perfect success with no challenges or mistakes",
            coaching_feedback="Sharing only successes can seem inauthentic. Including stories where you learned from difficulties shows self-awareness.",
            improvement_suggestion="Prepare at least 2 stories about challenges or failures, focusing on what you learned and how you grew."
        ),
        CommonMistake(
            mistake="Speaking Negatively",
            how_to_detect="Criticizes former employers, colleagues, or situations",
            coaching_feedback="Speaking negatively about past employers raises red flags. Interviewers wonder if you'll speak the same way about them.",
            improvement_suggestion="Reframe negatives as learning experiences. Focus on what you gained, not what was wrong."
        ),
        CommonMistake(
            mistake="Not Listening",
            how_to_detect="Gives pre-prepared answer that doesn't fit the specific question asked",
            coaching_feedback="It seems like you had an answer prepared but it didn't quite fit this specific question. Make sure to listen carefully.",
            improvement_suggestion="Take a breath after the question, make sure you understand it, then adapt your prepared material to actually answer it."
        ),
        CommonMistake(
            mistake="Lack of Enthusiasm",
            how_to_detect="Monotone delivery, no energy, seems disinterested",
            coaching_feedback="Your content was good but your delivery lacked energy. Enthusiasm about your experiences and the opportunity matters.",
            improvement_suggestion="Vary your tone, show emotion when appropriate, and let your genuine interest come through."
        ),
        CommonMistake(
            mistake="Underselling Yourself",
            how_to_detect="Diminishes own contributions, over-qualifies statements, apologetic tone",
            coaching_feedback="I noticed you said things like 'I guess' or 'it was nothing special.' Own your accomplishments confidently.",
            improvement_suggestion="Replace 'I just...' with 'I led...' Replace 'It was kind of a success' with 'We achieved X result.'"
        ),
    ]

    # ===========================================
    # VIRTUAL INTERVIEW SPECIFIC
    # ===========================================
    VIRTUAL_INTERVIEW_TIPS = {
        "environment": [
            "Clean, uncluttered background",
            "Good lighting on your face (not backlit)",
            "Quiet space with no interruptions",
            "Test your internet speed beforehand",
            "Close unnecessary programs and browser tabs"
        ],
        "technology": [
            "Test video platform in advance",
            "Use headphones to reduce echo",
            "Position camera at eye level",
            "Look at the camera, not the screen, to simulate eye contact",
            "Have a backup plan (phone number) if technology fails"
        ],
        "appearance": [
            "Dress professionally even if only visible from waist up",
            "Avoid busy patterns that don't video well",
            "Check your appearance on camera before the interview",
            "Remove distracting jewelry or accessories"
        ],
        "engagement": [
            "Nod and react visibly since subtle cues are harder to read",
            "Slight exaggeration of facial expressions helps convey engagement",
            "Take slightly longer pauses to account for lag",
            "Look at the camera when listening, not at yourself"
        ]
    }

    # ===========================================
    # QUESTIONS TO ASK THE INTERVIEWER
    # ===========================================
    QUESTIONS_TO_ASK = {
        "role_specific": [
            "What does success look like in this role in the first 90 days?",
            "What are the biggest challenges the person in this role will face?",
            "How has this role evolved over time?",
            "What's the team structure and who would I be working with most closely?"
        ],
        "culture_and_growth": [
            "How would you describe the team culture?",
            "What opportunities are there for professional development?",
            "How does the company support work-life balance?",
            "What do you enjoy most about working here?"
        ],
        "strategic": [
            "Where do you see the team/department in the next few years?",
            "What are the company's biggest priorities right now?",
            "How does this role contribute to the company's larger goals?",
            "What's the biggest opportunity you see for the team?"
        ],
        "process": [
            "What are the next steps in the interview process?",
            "Is there anything else I can provide that would be helpful?",
            "When can I expect to hear back about next steps?"
        ],
        "avoid_asking": [
            "What does your company do? (shows lack of research)",
            "How much vacation time do I get? (too early)",
            "What's the salary? (wait for them to bring it up or for offer stage)",
            "Did I get the job? (puts interviewer on the spot)"
        ]
    }

    @classmethod
    def get_coaching_for_mistake(cls, mistake_type: str) -> Optional[CommonMistake]:
        """Get coaching feedback for a specific mistake type"""
        for mistake in cls.COMMON_MISTAKES:
            if mistake_type.lower() in mistake.mistake.lower():
                return mistake
        return None

    @classmethod
    def get_recovery_strategy(cls, situation: str) -> Optional[RecoveryStrategy]:
        """Get recovery strategy for a specific situation"""
        for strategy in cls.RECOVERY_STRATEGIES:
            if situation.lower() in strategy.situation.lower():
                return strategy
        return None

    @classmethod
    def get_all_best_practices(cls) -> dict:
        """Get all best practices organized by category"""
        return {
            "preparation": cls.PREPARATION,
            "during_interview": cls.DURING_INTERVIEW,
            "virtual_tips": cls.VIRTUAL_INTERVIEW_TIPS,
            "questions_to_ask": cls.QUESTIONS_TO_ASK
        }


# Test
if __name__ == "__main__":
    print("Interview Best Practices")
    print("=" * 50)

    print("\n\nCommon Mistakes to Avoid:")
    for mistake in InterviewBestPractices.COMMON_MISTAKES[:3]:
        print(f"\n  Mistake: {mistake.mistake}")
        print(f"  Coaching: {mistake.coaching_feedback[:80]}...")

    print("\n\nRecovery Strategies:")
    for strategy in InterviewBestPractices.RECOVERY_STRATEGIES[:3]:
        print(f"\n  Situation: {strategy.situation}")
        print(f"  Phrase: {strategy.example_phrase[:80]}...")

    print("\n\nQuestions to Ask Interviewers:")
    for q in InterviewBestPractices.QUESTIONS_TO_ASK["role_specific"]:
        print(f"  - {q}")
