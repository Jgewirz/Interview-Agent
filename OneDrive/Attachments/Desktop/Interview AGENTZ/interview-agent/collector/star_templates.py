"""
STAR Method Templates and Scoring Rubrics
Provides structured evaluation criteria for behavioral interview responses
Based on professional interview standards and HBR best practices
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class STARRubric:
    """Scoring rubric for STAR method responses"""
    dimension: str
    weight: float
    level_1: str  # Poor
    level_3: str  # Below Average
    level_5: str  # Average
    level_7: str  # Good
    level_10: str  # Excellent


@dataclass
class ProbeQuestion:
    """Follow-up probe for incomplete answers"""
    trigger: str  # What triggers this probe
    question: str
    purpose: str


class STARMethodTemplates:
    """
    STAR Method (Situation, Task, Action, Result) templates and scoring
    Used to evaluate behavioral interview responses
    """

    # Core STAR Scoring Rubrics
    STAR_RUBRICS = [
        STARRubric(
            dimension="Situation/Context",
            weight=0.15,
            level_1="No context provided or completely irrelevant situation",
            level_3="Vague context, missing key details about setting or circumstances",
            level_5="Basic context provided but lacks specificity about stakeholders or constraints",
            level_7="Clear, specific context with relevant details about setting, stakeholders, and constraints",
            level_10="Vivid, compelling context that immediately engages listener and establishes clear stakes"
        ),
        STARRubric(
            dimension="Task/Challenge",
            weight=0.20,
            level_1="No clear task or challenge identified",
            level_3="Task mentioned but unclear what the candidate's specific responsibility was",
            level_5="Task is clear but doesn't convey difficulty or significance",
            level_7="Clear task with explanation of why it was challenging and what was at stake",
            level_10="Compelling challenge that demonstrates significant responsibility and clear success criteria"
        ),
        STARRubric(
            dimension="Action",
            weight=0.35,
            level_1="No specific actions described or only describes what the team did",
            level_3="Generic actions without specific steps or personal contribution unclear",
            level_5="Some specific actions but missing key steps or rationale for choices",
            level_7="Clear, specific actions taken by the candidate with explanation of approach and decision-making",
            level_10="Detailed, thoughtful actions showing initiative, problem-solving, and leadership with clear reasoning"
        ),
        STARRubric(
            dimension="Result/Impact",
            weight=0.30,
            level_1="No results mentioned or results unrelated to actions",
            level_3="Results mentioned but vague or not quantified",
            level_5="Some results but missing quantification or broader impact",
            level_7="Clear, quantified results with explanation of impact on team/organization",
            level_10="Compelling results with specific metrics, broader organizational impact, and lessons learned"
        ),
    ]

    # Communication Quality Rubrics
    COMMUNICATION_RUBRICS = [
        STARRubric(
            dimension="Clarity",
            weight=0.25,
            level_1="Rambling, disorganized, very hard to follow",
            level_3="Some structure but frequent tangents, unclear main points",
            level_5="Generally clear but some filler words or minor tangents",
            level_7="Well-organized, easy to follow with smooth transitions",
            level_10="Exceptionally clear, concise, and engaging throughout"
        ),
        STARRubric(
            dimension="Conciseness",
            weight=0.20,
            level_1="Extremely long-winded, never gets to the point",
            level_3="Too much unnecessary detail, takes too long to deliver key points",
            level_5="Adequate length but could be more efficient",
            level_7="Appropriate length, good balance of detail and efficiency",
            level_10="Perfect length - comprehensive but not a word wasted"
        ),
        STARRubric(
            dimension="Engagement",
            weight=0.15,
            level_1="Monotone, boring, interviewer struggles to stay engaged",
            level_3="Low energy, minimal variation in tone or pace",
            level_5="Adequate delivery but not particularly engaging",
            level_7="Engaging delivery with appropriate energy and variation",
            level_10="Captivating storyteller, interviewer fully engaged throughout"
        ),
        STARRubric(
            dimension="Confidence",
            weight=0.20,
            level_1="Extremely nervous, undermines credibility of story",
            level_3="Noticeably uncertain, frequent hedging or apologizing",
            level_5="Reasonably confident with occasional uncertainty",
            level_7="Confident delivery without arrogance",
            level_10="Perfectly balanced confidence - assured but humble"
        ),
        STARRubric(
            dimension="Authenticity",
            weight=0.20,
            level_1="Obviously rehearsed script or clearly fabricated",
            level_3="Feels mechanical or generic, like reading from a template",
            level_5="Generally authentic but some parts feel rehearsed",
            level_7="Natural and genuine, clearly their own experience",
            level_10="Deeply authentic with appropriate vulnerability and honesty"
        ),
    ]

    # Probe questions for incomplete STAR responses
    STAR_PROBES = [
        # Missing Situation
        ProbeQuestion(
            trigger="situation_missing",
            question="Can you set the scene for me? What was the context or setting?",
            purpose="Elicit specific context about when/where/who"
        ),
        ProbeQuestion(
            trigger="situation_vague",
            question="Who else was involved in this situation?",
            purpose="Get more specific details about stakeholders"
        ),
        ProbeQuestion(
            trigger="situation_vague",
            question="What was at stake in this situation?",
            purpose="Understand the significance and consequences"
        ),

        # Missing Task
        ProbeQuestion(
            trigger="task_missing",
            question="What specifically was your role or responsibility in this?",
            purpose="Clarify the candidate's specific ownership"
        ),
        ProbeQuestion(
            trigger="task_unclear",
            question="What were you trying to achieve?",
            purpose="Understand the goal or objective"
        ),
        ProbeQuestion(
            trigger="task_unclear",
            question="What made this challenging?",
            purpose="Understand the difficulty level"
        ),

        # Missing Action
        ProbeQuestion(
            trigger="action_missing",
            question="What specific steps did you take?",
            purpose="Get concrete actions, not just outcomes"
        ),
        ProbeQuestion(
            trigger="action_team_focused",
            question="What did YOU specifically do? I'd love to hear about your personal contribution.",
            purpose="Separate individual contribution from team effort"
        ),
        ProbeQuestion(
            trigger="action_vague",
            question="Walk me through your decision-making process.",
            purpose="Understand how they approached the problem"
        ),
        ProbeQuestion(
            trigger="action_vague",
            question="Why did you choose that particular approach?",
            purpose="Assess reasoning and judgment"
        ),
        ProbeQuestion(
            trigger="action_incomplete",
            question="What happened next?",
            purpose="Continue the narrative"
        ),

        # Missing Result
        ProbeQuestion(
            trigger="result_missing",
            question="What was the outcome?",
            purpose="Get closure on the story"
        ),
        ProbeQuestion(
            trigger="result_vague",
            question="How did you measure success?",
            purpose="Get quantifiable results"
        ),
        ProbeQuestion(
            trigger="result_vague",
            question="What was the impact on the team or organization?",
            purpose="Understand broader significance"
        ),
        ProbeQuestion(
            trigger="result_without_learning",
            question="What did you learn from this experience?",
            purpose="Assess reflection and growth"
        ),
        ProbeQuestion(
            trigger="result_without_learning",
            question="What would you do differently if faced with a similar situation?",
            purpose="Assess self-awareness and continuous improvement"
        ),
    ]

    # Red flags to watch for
    RED_FLAGS = {
        "no_i_statements": {
            "description": "Always says 'we' never 'I' - unclear what they personally did",
            "severity": "medium",
            "follow_up": "What was your specific role in this?"
        },
        "blame_others": {
            "description": "Blames others for failures without taking any responsibility",
            "severity": "high",
            "follow_up": "Looking back, is there anything you could have done differently?"
        },
        "perfect_stories_only": {
            "description": "Only shares success stories, avoids any challenge or failure",
            "severity": "medium",
            "follow_up": "Tell me about a time things didn't go as planned."
        },
        "badmouthing": {
            "description": "Speaks negatively about former employers, colleagues, or customers",
            "severity": "high",
            "follow_up": None  # Just note it, don't probe further
        },
        "inconsistencies": {
            "description": "Details change or contradict each other",
            "severity": "high",
            "follow_up": "Help me understand - earlier you mentioned X, but now you're saying Y?"
        },
        "vague_metrics": {
            "description": "Claims success but can't provide any specific numbers",
            "severity": "medium",
            "follow_up": "Do you have any specific numbers or metrics you can share?"
        },
        "rehearsed_response": {
            "description": "Answer sounds memorized, no natural pauses or thinking",
            "severity": "low",
            "follow_up": "Tell me more about [specific detail]"
        },
        "deflection": {
            "description": "Consistently redirects questions without answering",
            "severity": "high",
            "follow_up": "I'd really like to hear about YOUR experience with this."
        },
    }

    # Competency-to-STAR mapping
    COMPETENCY_INDICATORS = {
        "leadership": [
            "took initiative", "led the team", "motivated others", "made decisions",
            "set direction", "influenced stakeholders", "coached", "mentored"
        ],
        "problem_solving": [
            "analyzed", "identified root cause", "developed solution", "troubleshot",
            "investigated", "diagnosed", "resolved", "fixed"
        ],
        "communication": [
            "presented", "explained", "clarified", "negotiated", "persuaded",
            "documented", "reported", "facilitated"
        ],
        "teamwork": [
            "collaborated", "partnered", "coordinated", "supported",
            "contributed", "helped", "shared"
        ],
        "adaptability": [
            "adjusted", "pivoted", "changed approach", "learned quickly",
            "handled ambiguity", "remained flexible"
        ],
        "results_orientation": [
            "achieved", "exceeded", "delivered", "completed", "improved",
            "increased", "decreased", "saved", "generated"
        ],
        "customer_focus": [
            "understood needs", "satisfied customer", "resolved complaint",
            "improved experience", "built relationship"
        ],
        "integrity": [
            "did the right thing", "took responsibility", "was honest",
            "maintained confidentiality", "followed ethics"
        ],
    }

    @classmethod
    def get_all_rubrics(cls) -> dict:
        """Get all rubrics organized by type"""
        return {
            "star_components": cls.STAR_RUBRICS,
            "communication": cls.COMMUNICATION_RUBRICS
        }

    @classmethod
    def get_probes_for_gap(cls, gap_type: str) -> list[ProbeQuestion]:
        """Get probe questions for a specific gap in the STAR response"""
        return [p for p in cls.STAR_PROBES if p.trigger.startswith(gap_type)]

    @classmethod
    def identify_competencies(cls, response_text: str) -> list[str]:
        """Identify competencies demonstrated in a response"""
        response_lower = response_text.lower()
        demonstrated = []

        for competency, indicators in cls.COMPETENCY_INDICATORS.items():
            if any(indicator in response_lower for indicator in indicators):
                demonstrated.append(competency)

        return demonstrated

    @classmethod
    def get_scoring_template(cls) -> dict:
        """Get a complete scoring template for evaluating responses"""
        return {
            "star_components": {
                rubric.dimension: {
                    "weight": rubric.weight,
                    "score": None,  # 1-10
                    "notes": "",
                    "criteria": {
                        1: rubric.level_1,
                        3: rubric.level_3,
                        5: rubric.level_5,
                        7: rubric.level_7,
                        10: rubric.level_10
                    }
                }
                for rubric in cls.STAR_RUBRICS
            },
            "communication": {
                rubric.dimension: {
                    "weight": rubric.weight,
                    "score": None,
                    "notes": "",
                    "criteria": {
                        1: rubric.level_1,
                        3: rubric.level_3,
                        5: rubric.level_5,
                        7: rubric.level_7,
                        10: rubric.level_10
                    }
                }
                for rubric in cls.COMMUNICATION_RUBRICS
            },
            "red_flags_observed": [],
            "competencies_demonstrated": [],
            "overall_notes": ""
        }


# Test
if __name__ == "__main__":
    print("STAR Method Templates")
    print("=" * 50)

    print("\nSTAR Component Rubrics:")
    for rubric in STARMethodTemplates.STAR_RUBRICS:
        print(f"\n  {rubric.dimension} (weight: {rubric.weight})")
        print(f"    Level 1: {rubric.level_1[:60]}...")
        print(f"    Level 10: {rubric.level_10[:60]}...")

    print("\n\nProbe Questions for Missing Actions:")
    probes = STARMethodTemplates.get_probes_for_gap("action")
    for probe in probes:
        print(f"  - {probe.question}")

    print("\n\nRed Flags:")
    for flag, info in STARMethodTemplates.RED_FLAGS.items():
        print(f"  [{info['severity'].upper()}] {flag}: {info['description']}")

    # Test competency detection
    sample_response = "I led a team of 5 engineers to analyze the problem and we delivered the solution ahead of schedule, exceeding our target by 20%."
    competencies = STARMethodTemplates.identify_competencies(sample_response)
    print(f"\n\nCompetencies in sample response: {competencies}")
