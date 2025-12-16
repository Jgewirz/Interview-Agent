"""
Competency-Based Interview Questions
Derived from ONET, OPM, SHRM, and university career services
Covers core workplace competencies applicable across industries
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class CompetencyQuestion:
    question_text: str
    competency: str
    category: str  # behavioral, situational
    job_role: Optional[str]
    difficulty: int
    source: str


class CompetencyQuestionsLoader:
    """
    Load competency-based interview questions derived from:
    - O*NET Database (US Dept of Labor) - CC BY 4.0
    - OPM Structured Interview Guidelines (Public Domain)
    - University Career Services (Educational use)
    - SHRM Competency Model (Professional guidance)
    """

    # Communication Competency
    COMMUNICATION = [
        {"q": "Describe a time when you had to explain a complex topic to someone with no background in the subject.", "diff": 3},
        {"q": "Tell me about a situation where miscommunication caused a problem. How did you resolve it?", "diff": 3},
        {"q": "Give an example of how you've adapted your communication style for different audiences.", "diff": 3},
        {"q": "Describe a presentation you gave that was particularly successful. What made it effective?", "diff": 3},
        {"q": "Tell me about a time you had to deliver bad news. How did you handle it?", "diff": 4},
        {"q": "How do you ensure your written communications are clear and effective?", "diff": 2},
        {"q": "Describe a situation where you had to persuade others through written communication.", "diff": 3},
        {"q": "Tell me about a time when active listening helped you resolve a problem.", "diff": 3},
    ]

    # Teamwork/Collaboration
    TEAMWORK = [
        {"q": "Describe your role in a successful team project.", "diff": 2},
        {"q": "Tell me about a time you had to work with someone whose work style was very different from yours.", "diff": 3},
        {"q": "Give an example of how you contributed to team morale during a difficult project.", "diff": 3},
        {"q": "Describe a situation where you had to collaborate with people from different departments.", "diff": 3},
        {"q": "Tell me about a time when your team faced a conflict. How was it resolved?", "diff": 4},
        {"q": "How do you ensure everyone's voice is heard in team meetings?", "diff": 3},
        {"q": "Describe a time when you had to rely on others to complete your work.", "diff": 3},
        {"q": "Tell me about building relationships with colleagues in a remote work environment.", "diff": 3},
    ]

    # Problem Solving / Analytical Thinking
    PROBLEM_SOLVING = [
        {"q": "Describe a complex problem you solved. Walk me through your approach.", "diff": 3},
        {"q": "Tell me about a time when you had to make a decision without having all the information you needed.", "diff": 4},
        {"q": "Give an example of how you identified the root cause of a recurring problem.", "diff": 3},
        {"q": "Describe a situation where you had to analyze data to make a recommendation.", "diff": 3},
        {"q": "Tell me about a creative solution you developed for a work challenge.", "diff": 3},
        {"q": "How do you approach problems that don't have obvious solutions?", "diff": 4},
        {"q": "Describe a time when you had to troubleshoot something under pressure.", "diff": 4},
        {"q": "Give an example of using critical thinking to challenge an assumption.", "diff": 4},
    ]

    # Leadership
    LEADERSHIP = [
        {"q": "Describe a time when you led a team through a challenging situation.", "diff": 4},
        {"q": "Tell me about a time when you had to motivate others who were struggling.", "diff": 3},
        {"q": "Give an example of how you've developed someone on your team.", "diff": 3},
        {"q": "Describe a situation where you had to make an unpopular decision as a leader.", "diff": 4},
        {"q": "How do you delegate tasks while ensuring accountability?", "diff": 3},
        {"q": "Tell me about a time you led by example.", "diff": 3},
        {"q": "Describe how you've built trust with your team.", "diff": 3},
        {"q": "Give an example of leading without formal authority.", "diff": 4},
    ]

    # Adaptability / Flexibility
    ADAPTABILITY = [
        {"q": "Describe a time when you had to adjust to a significant change at work.", "diff": 3},
        {"q": "Tell me about a situation where your priorities suddenly shifted.", "diff": 3},
        {"q": "Give an example of how you've learned from a failure or setback.", "diff": 4},
        {"q": "Describe a time when you had to work outside your comfort zone.", "diff": 3},
        {"q": "How do you stay productive when facing uncertainty?", "diff": 3},
        {"q": "Tell me about adapting your approach when your initial plan wasn't working.", "diff": 3},
        {"q": "Describe a situation where you embraced a new technology or process.", "diff": 3},
        {"q": "Give an example of maintaining composure during a crisis.", "diff": 4},
    ]

    # Time Management / Organization
    TIME_MANAGEMENT = [
        {"q": "How do you prioritize when you have multiple urgent deadlines?", "diff": 3},
        {"q": "Describe a time when you had to juggle competing priorities.", "diff": 3},
        {"q": "Tell me about a project where you had to manage your time very carefully.", "diff": 3},
        {"q": "Give an example of how you've improved your productivity.", "diff": 3},
        {"q": "Describe a situation where you had to say no to a request to meet a deadline.", "diff": 3},
        {"q": "How do you plan your work when you have a large, complex project?", "diff": 3},
        {"q": "Tell me about meeting a tight deadline. What strategies did you use?", "diff": 3},
        {"q": "Describe how you handle interruptions while working on important tasks.", "diff": 3},
    ]

    # Initiative / Self-Direction
    INITIATIVE = [
        {"q": "Tell me about a time you identified and pursued an opportunity without being asked.", "diff": 3},
        {"q": "Describe a situation where you went above and beyond your job responsibilities.", "diff": 3},
        {"q": "Give an example of a process or procedure you improved on your own initiative.", "diff": 3},
        {"q": "How do you stay motivated when working independently?", "diff": 3},
        {"q": "Tell me about a time you anticipated a problem and prevented it.", "diff": 4},
        {"q": "Describe a project you initiated that benefited your team or organization.", "diff": 4},
        {"q": "Give an example of seeking out learning opportunities on your own.", "diff": 2},
        {"q": "How do you handle situations where you don't have clear direction?", "diff": 3},
    ]

    # Customer Focus / Service Orientation
    CUSTOMER_FOCUS = [
        {"q": "Describe a time when you turned an unhappy customer into a satisfied one.", "diff": 3},
        {"q": "Tell me about going the extra mile for a customer or client.", "diff": 3},
        {"q": "Give an example of anticipating a customer's needs before they asked.", "diff": 4},
        {"q": "How do you balance customer requests with company policies?", "diff": 3},
        {"q": "Describe a situation where you had to say no to a customer. How did you handle it?", "diff": 4},
        {"q": "Tell me about receiving and acting on customer feedback.", "diff": 3},
        {"q": "Give an example of how you've built a long-term customer relationship.", "diff": 3},
        {"q": "Describe handling a difficult or demanding customer professionally.", "diff": 4},
    ]

    # Integrity / Ethics
    INTEGRITY = [
        {"q": "Describe a situation where you had to stand up for what you believed was right.", "diff": 4},
        {"q": "Tell me about a time you faced an ethical dilemma at work.", "diff": 4},
        {"q": "Give an example of admitting a mistake and taking responsibility.", "diff": 3},
        {"q": "How do you handle situations where you disagree with company policy?", "diff": 4},
        {"q": "Describe a time when honesty was difficult but necessary.", "diff": 4},
        {"q": "Tell me about maintaining confidentiality in a challenging situation.", "diff": 3},
        {"q": "Give an example of choosing the right thing over the easy thing.", "diff": 4},
        {"q": "How do you build and maintain trust with colleagues?", "diff": 3},
    ]

    # Decision Making
    DECISION_MAKING = [
        {"q": "Describe a difficult decision you made at work. What was your process?", "diff": 3},
        {"q": "Tell me about a time when you made a decision that turned out to be wrong.", "diff": 4},
        {"q": "Give an example of making a quick decision under pressure.", "diff": 4},
        {"q": "How do you involve others in your decision-making process?", "diff": 3},
        {"q": "Describe weighing pros and cons for a significant work decision.", "diff": 3},
        {"q": "Tell me about a decision you made that was unpopular but correct.", "diff": 4},
        {"q": "Give an example of changing your mind based on new information.", "diff": 3},
        {"q": "How do you make decisions when data is limited or conflicting?", "diff": 4},
    ]

    # Conflict Resolution
    CONFLICT_RESOLUTION = [
        {"q": "Describe a conflict you had with a coworker. How did you resolve it?", "diff": 3},
        {"q": "Tell me about mediating a disagreement between team members.", "diff": 4},
        {"q": "Give an example of turning a conflict into a positive outcome.", "diff": 4},
        {"q": "How do you approach conversations you know will be difficult?", "diff": 3},
        {"q": "Describe a situation where you had to compromise to resolve a conflict.", "diff": 3},
        {"q": "Tell me about handling criticism from a colleague.", "diff": 3},
        {"q": "Give an example of managing your emotions during a heated discussion.", "diff": 4},
        {"q": "How do you prevent conflicts from escalating?", "diff": 3},
    ]

    # Attention to Detail
    ATTENTION_TO_DETAIL = [
        {"q": "Describe a time when your attention to detail prevented a problem.", "diff": 3},
        {"q": "Tell me about catching an error that others missed.", "diff": 3},
        {"q": "Give an example of balancing attention to detail with meeting deadlines.", "diff": 3},
        {"q": "How do you ensure accuracy in your work?", "diff": 2},
        {"q": "Describe a situation where a small detail made a big difference.", "diff": 3},
        {"q": "Tell me about reviewing complex work for quality.", "diff": 3},
        {"q": "Give an example of creating systems to minimize errors.", "diff": 3},
        {"q": "How do you maintain focus on details during repetitive tasks?", "diff": 3},
    ]

    # Strategic Thinking
    STRATEGIC_THINKING = [
        {"q": "Describe a time when you contributed to long-term planning.", "diff": 4},
        {"q": "Tell me about identifying an opportunity that others overlooked.", "diff": 4},
        {"q": "Give an example of aligning your work with broader organizational goals.", "diff": 3},
        {"q": "How do you balance short-term demands with long-term objectives?", "diff": 4},
        {"q": "Describe analyzing trends to inform a business decision.", "diff": 4},
        {"q": "Tell me about anticipating changes in your industry.", "diff": 4},
        {"q": "Give an example of thinking several steps ahead to solve a problem.", "diff": 4},
        {"q": "How do you ensure your team understands the 'big picture'?", "diff": 3},
    ]

    # Continuous Learning
    CONTINUOUS_LEARNING = [
        {"q": "How do you stay current in your field?", "diff": 2},
        {"q": "Tell me about a skill you recently developed.", "diff": 2},
        {"q": "Describe applying something you learned to improve your work.", "diff": 3},
        {"q": "Give an example of seeking feedback to improve your performance.", "diff": 3},
        {"q": "How do you approach learning from failures?", "diff": 3},
        {"q": "Tell me about a time you had to quickly learn something new.", "diff": 3},
        {"q": "Describe how you share knowledge with colleagues.", "diff": 3},
        {"q": "Give an example of stepping outside your expertise to learn.", "diff": 3},
    ]

    def load_all(self) -> list[CompetencyQuestion]:
        """Load all competency-based questions"""
        questions = []

        competencies = [
            (self.COMMUNICATION, "Communication"),
            (self.TEAMWORK, "Teamwork"),
            (self.PROBLEM_SOLVING, "Problem Solving"),
            (self.LEADERSHIP, "Leadership"),
            (self.ADAPTABILITY, "Adaptability"),
            (self.TIME_MANAGEMENT, "Time Management"),
            (self.INITIATIVE, "Initiative"),
            (self.CUSTOMER_FOCUS, "Customer Focus"),
            (self.INTEGRITY, "Integrity"),
            (self.DECISION_MAKING, "Decision Making"),
            (self.CONFLICT_RESOLUTION, "Conflict Resolution"),
            (self.ATTENTION_TO_DETAIL, "Attention to Detail"),
            (self.STRATEGIC_THINKING, "Strategic Thinking"),
            (self.CONTINUOUS_LEARNING, "Continuous Learning"),
        ]

        for q_set, competency in competencies:
            for item in q_set:
                questions.append(CompetencyQuestion(
                    question_text=item["q"],
                    competency=competency,
                    category="behavioral",
                    job_role=None,  # Applicable to all roles
                    difficulty=item["diff"],
                    source="onet-opm-shrm-derived"
                ))

        return questions


# Test
if __name__ == "__main__":
    loader = CompetencyQuestionsLoader()
    questions = loader.load_all()

    print(f"Total competency questions: {len(questions)}")

    # Group by competency
    competency_counts = {}
    for q in questions:
        competency_counts[q.competency] = competency_counts.get(q.competency, 0) + 1

    print("\nBy competency:")
    for comp, count in sorted(competency_counts.items()):
        print(f"  {comp}: {count}")

    # Difficulty distribution
    diff_counts = {}
    for q in questions:
        diff_counts[q.difficulty] = diff_counts.get(q.difficulty, 0) + 1

    print("\nBy difficulty:")
    for diff, count in sorted(diff_counts.items()):
        print(f"  Level {diff}: {count}")
