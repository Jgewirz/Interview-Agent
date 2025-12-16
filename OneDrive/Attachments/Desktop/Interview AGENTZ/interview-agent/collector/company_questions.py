"""
Company-Specific Interview Questions
Curated questions from major companies (Amazon, Google, Microsoft, etc.)
Based on publicly shared interview experiences and company guidance
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class CompanyQuestion:
    question_text: str
    answer_guidance: Optional[str]
    category: str  # behavioral, technical, situational
    company: str
    principle: Optional[str]  # e.g., "Customer Obsession" for Amazon
    job_role: Optional[str]
    difficulty: int
    source: str


class CompanyQuestionsLoader:
    """Load company-specific interview questions"""

    # Amazon Leadership Principles Questions
    # Source: Publicly shared interview experiences, company guidance
    AMAZON_LP_QUESTIONS = [
        # Customer Obsession
        {"q": "Tell me about a time when you had to make a decision that wasn't popular with customers initially but was right for them long-term.", "lp": "Customer Obsession", "diff": 4},
        {"q": "Describe a situation where you went above and beyond for a customer.", "lp": "Customer Obsession", "diff": 3},
        {"q": "Who was your most difficult customer? How did you handle the situation?", "lp": "Customer Obsession", "diff": 4},
        {"q": "Give an example of when you used customer feedback to improve a product or service.", "lp": "Customer Obsession", "diff": 3},

        # Ownership
        {"q": "Tell me about a time you took on a task beyond your responsibilities.", "lp": "Ownership", "diff": 3},
        {"q": "Describe a situation where you saw a problem and fixed it without being asked.", "lp": "Ownership", "diff": 3},
        {"q": "Give an example of a time you took ownership of a project that was failing.", "lp": "Ownership", "diff": 4},
        {"q": "Tell me about a long-term project you managed. How did you keep it on track?", "lp": "Ownership", "diff": 3},

        # Invent and Simplify
        {"q": "Tell me about a time when you created a new solution or process.", "lp": "Invent and Simplify", "diff": 3},
        {"q": "Describe a complex problem you simplified.", "lp": "Invent and Simplify", "diff": 3},
        {"q": "Give an example of when you challenged conventional thinking to improve something.", "lp": "Invent and Simplify", "diff": 4},

        # Are Right, A Lot
        {"q": "Tell me about a time when you had to make a decision with incomplete information.", "lp": "Are Right, A Lot", "diff": 4},
        {"q": "Describe a situation where you were wrong. How did you handle it?", "lp": "Are Right, A Lot", "diff": 4},
        {"q": "Give an example of a time when your judgment was challenged.", "lp": "Are Right, A Lot", "diff": 3},

        # Learn and Be Curious
        {"q": "Tell me about something new you learned recently that excited you.", "lp": "Learn and Be Curious", "diff": 2},
        {"q": "Describe a time when you had to learn something quickly to solve a problem.", "lp": "Learn and Be Curious", "diff": 3},
        {"q": "How do you stay current with industry trends?", "lp": "Learn and Be Curious", "diff": 2},

        # Hire and Develop the Best
        {"q": "Tell me about the best hire you ever made. What made them successful?", "lp": "Hire and Develop the Best", "diff": 3},
        {"q": "Describe how you've helped develop someone on your team.", "lp": "Hire and Develop the Best", "diff": 3},
        {"q": "Give an example of how you've identified talent in your organization.", "lp": "Hire and Develop the Best", "diff": 3},

        # Insist on the Highest Standards
        {"q": "Tell me about a time when you refused to compromise on quality.", "lp": "Insist on the Highest Standards", "diff": 3},
        {"q": "Describe a situation where you raised the performance bar for your team.", "lp": "Insist on the Highest Standards", "diff": 3},
        {"q": "Give an example of when you caught a defect or issue others missed.", "lp": "Insist on the Highest Standards", "diff": 3},

        # Think Big
        {"q": "Tell me about your most ambitious goal and how you achieved it.", "lp": "Think Big", "diff": 3},
        {"q": "Describe a time when you proposed a bold idea that was implemented.", "lp": "Think Big", "diff": 4},
        {"q": "How do you inspire others to think bigger?", "lp": "Think Big", "diff": 3},

        # Bias for Action
        {"q": "Tell me about a time when you had to make a quick decision without all the data.", "lp": "Bias for Action", "diff": 3},
        {"q": "Describe a situation where speed was critical. How did you respond?", "lp": "Bias for Action", "diff": 3},
        {"q": "Give an example of calculated risk you took.", "lp": "Bias for Action", "diff": 4},

        # Frugality
        {"q": "Tell me about a time when you had to accomplish a goal with limited resources.", "lp": "Frugality", "diff": 3},
        {"q": "Describe a creative solution you developed because of budget constraints.", "lp": "Frugality", "diff": 3},

        # Earn Trust
        {"q": "Tell me about a time when you had to deliver difficult feedback.", "lp": "Earn Trust", "diff": 3},
        {"q": "Describe a situation where you had to rebuild trust with someone.", "lp": "Earn Trust", "diff": 4},
        {"q": "Give an example of when you admitted a mistake to your team.", "lp": "Earn Trust", "diff": 3},

        # Dive Deep
        {"q": "Tell me about a time when you had to dig into the details to solve a problem.", "lp": "Dive Deep", "diff": 3},
        {"q": "Describe a situation where surface-level analysis wasn't enough.", "lp": "Dive Deep", "diff": 3},
        {"q": "How do you balance staying informed on details while leading a team?", "lp": "Dive Deep", "diff": 3},

        # Have Backbone; Disagree and Commit
        {"q": "Tell me about a time when you disagreed with your manager.", "lp": "Have Backbone; Disagree and Commit", "diff": 4},
        {"q": "Describe a situation where you pushed back on a decision but then fully committed.", "lp": "Have Backbone; Disagree and Commit", "diff": 4},
        {"q": "Give an example of when you stood up for what you believed was right.", "lp": "Have Backbone; Disagree and Commit", "diff": 4},

        # Deliver Results
        {"q": "Tell me about a time when you delivered a project under difficult circumstances.", "lp": "Deliver Results", "diff": 3},
        {"q": "Describe your most significant professional achievement.", "lp": "Deliver Results", "diff": 3},
        {"q": "Give an example of when you overcame obstacles to deliver results.", "lp": "Deliver Results", "diff": 3},
    ]

    # Google Interview Questions
    GOOGLE_QUESTIONS = [
        # Googleyness and Leadership
        {"q": "Tell me about a time you showed leadership without a title.", "cat": "behavioral", "diff": 3},
        {"q": "Describe a situation where you navigated ambiguity successfully.", "cat": "behavioral", "diff": 4},
        {"q": "How do you handle disagreements in a team setting?", "cat": "behavioral", "diff": 3},
        {"q": "Tell me about a time you took an unpopular stance.", "cat": "behavioral", "diff": 4},
        {"q": "Describe how you've mentored or helped others grow.", "cat": "behavioral", "diff": 3},

        # Problem Solving / Analytical
        {"q": "How many golf balls fit in a school bus?", "cat": "analytical", "diff": 3},
        {"q": "How would you explain a database to your 8-year-old nephew?", "cat": "analytical", "diff": 2},
        {"q": "If you could only choose one metric to track for Gmail, what would it be?", "cat": "analytical", "diff": 4},

        # Product/Technical
        {"q": "How would you improve Google Maps?", "cat": "product", "diff": 3},
        {"q": "Design a notification system for Google Calendar.", "cat": "technical", "diff": 4},
        {"q": "How would you detect fraud in Google Ads?", "cat": "technical", "diff": 4},
    ]

    # Microsoft Interview Questions
    MICROSOFT_QUESTIONS = [
        {"q": "Why do you want to work at Microsoft?", "cat": "general", "diff": 2},
        {"q": "Tell me about a project that showcases your technical abilities.", "cat": "behavioral", "diff": 3},
        {"q": "How do you handle receiving negative feedback?", "cat": "behavioral", "diff": 3},
        {"q": "Describe a time you had to learn a new technology quickly.", "cat": "behavioral", "diff": 3},
        {"q": "Tell me about a time you failed and what you learned.", "cat": "behavioral", "diff": 4},
        {"q": "How would you design Excel's autofill feature?", "cat": "technical", "diff": 4},
        {"q": "Design a URL shortener service.", "cat": "technical", "diff": 4},
        {"q": "How would you improve Microsoft Teams?", "cat": "product", "diff": 3},
    ]

    # Meta (Facebook) Interview Questions
    META_QUESTIONS = [
        {"q": "Why do you want to work at Meta?", "cat": "general", "diff": 2},
        {"q": "Tell me about a time you had to ship something quickly.", "cat": "behavioral", "diff": 3},
        {"q": "How do you prioritize when everything seems urgent?", "cat": "behavioral", "diff": 3},
        {"q": "Describe a time when you had to collaborate across teams.", "cat": "behavioral", "diff": 3},
        {"q": "Tell me about your biggest technical challenge and how you solved it.", "cat": "behavioral", "diff": 4},
        {"q": "How would you design Facebook's news feed ranking system?", "cat": "technical", "diff": 5},
        {"q": "Design Instagram Stories.", "cat": "product", "diff": 4},
        {"q": "How would you detect fake accounts on Facebook?", "cat": "technical", "diff": 4},
    ]

    # Product Manager Specific Questions
    PM_QUESTIONS = [
        {"q": "How would you prioritize features for a new product launch?", "cat": "product", "diff": 3, "role": "Product Manager"},
        {"q": "Tell me about a product you love and how you would improve it.", "cat": "product", "diff": 3, "role": "Product Manager"},
        {"q": "How do you measure the success of a product?", "cat": "product", "diff": 3, "role": "Product Manager"},
        {"q": "Describe your process for gathering and incorporating user feedback.", "cat": "product", "diff": 3, "role": "Product Manager"},
        {"q": "How would you handle disagreement between engineering and design?", "cat": "behavioral", "diff": 4, "role": "Product Manager"},
        {"q": "Design a product for elderly people to stay connected with family.", "cat": "product", "diff": 4, "role": "Product Manager"},
        {"q": "You have 10 million users but growth is flat. What do you do?", "cat": "product", "diff": 4, "role": "Product Manager"},
        {"q": "How would you launch a new feature in an emerging market?", "cat": "product", "diff": 4, "role": "Product Manager"},
        {"q": "What metrics would you track for a social media app?", "cat": "analytical", "diff": 3, "role": "Product Manager"},
        {"q": "How do you say no to stakeholders asking for features?", "cat": "behavioral", "diff": 3, "role": "Product Manager"},
    ]

    # Data Science / Analytics Questions
    DATA_SCIENCE_QUESTIONS = [
        {"q": "How would you explain a complex analysis to a non-technical stakeholder?", "cat": "behavioral", "diff": 3, "role": "Data Scientist"},
        {"q": "Tell me about a time when data led you to an unexpected conclusion.", "cat": "behavioral", "diff": 3, "role": "Data Scientist"},
        {"q": "How do you handle missing data in your analysis?", "cat": "technical", "diff": 3, "role": "Data Scientist"},
        {"q": "Explain the bias-variance tradeoff.", "cat": "technical", "diff": 3, "role": "Data Scientist"},
        {"q": "How would you design an A/B test for a new feature?", "cat": "technical", "diff": 4, "role": "Data Scientist"},
        {"q": "What's the difference between L1 and L2 regularization?", "cat": "technical", "diff": 3, "role": "Data Scientist"},
        {"q": "How do you evaluate the performance of a classification model?", "cat": "technical", "diff": 3, "role": "Data Scientist"},
        {"q": "Describe a machine learning project you've worked on end-to-end.", "cat": "behavioral", "diff": 3, "role": "Data Scientist"},
        {"q": "How would you detect fraud in financial transactions?", "cat": "technical", "diff": 4, "role": "Data Scientist"},
        {"q": "What's the Central Limit Theorem and why is it important?", "cat": "technical", "diff": 3, "role": "Data Scientist"},
    ]

    # Consulting Case Interview Questions
    CONSULTING_QUESTIONS = [
        {"q": "Our client is a retail chain seeing declining sales. How would you approach this problem?", "cat": "case", "diff": 4, "role": "Business Analyst"},
        {"q": "A pharmaceutical company wants to enter a new market. What factors should they consider?", "cat": "case", "diff": 4, "role": "Business Analyst"},
        {"q": "How many gas stations are in the United States?", "cat": "estimation", "diff": 3, "role": "Business Analyst"},
        {"q": "A coffee chain wants to increase profitability. Where would you start?", "cat": "case", "diff": 3, "role": "Business Analyst"},
        {"q": "Your client's competitor just cut prices by 20%. What should they do?", "cat": "case", "diff": 4, "role": "Business Analyst"},
        {"q": "Walk me through how you would structure a problem you've never seen before.", "cat": "behavioral", "diff": 3, "role": "Business Analyst"},
        {"q": "Tell me about a time you had to influence without authority.", "cat": "behavioral", "diff": 4, "role": "Business Analyst"},
        {"q": "How many piano tuners are in Chicago?", "cat": "estimation", "diff": 3, "role": "Business Analyst"},
    ]

    # Sales Interview Questions
    SALES_QUESTIONS = [
        {"q": "Tell me about your most successful sale and why it worked.", "cat": "behavioral", "diff": 3, "role": "Sales Representative"},
        {"q": "How do you handle rejection?", "cat": "behavioral", "diff": 3, "role": "Sales Representative"},
        {"q": "Describe your sales process from prospecting to close.", "cat": "behavioral", "diff": 3, "role": "Sales Representative"},
        {"q": "Tell me about a deal you lost and what you learned.", "cat": "behavioral", "diff": 4, "role": "Sales Representative"},
        {"q": "How do you prioritize your pipeline?", "cat": "behavioral", "diff": 3, "role": "Sales Representative"},
        {"q": "Sell me this pen.", "cat": "roleplay", "diff": 3, "role": "Sales Representative"},
        {"q": "What do you do when a prospect goes dark?", "cat": "situational", "diff": 3, "role": "Sales Representative"},
        {"q": "How do you research prospects before reaching out?", "cat": "behavioral", "diff": 2, "role": "Sales Representative"},
        {"q": "Tell me about a time you exceeded your quota significantly.", "cat": "behavioral", "diff": 3, "role": "Sales Representative"},
        {"q": "How do you build rapport with clients?", "cat": "behavioral", "diff": 2, "role": "Sales Representative"},
    ]

    def load_all(self) -> list[CompanyQuestion]:
        """Load all company-specific questions"""
        questions = []

        # Amazon LP Questions
        for item in self.AMAZON_LP_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category="behavioral",
                company="Amazon",
                principle=item["lp"],
                job_role=None,
                difficulty=item["diff"],
                source="amazon-leadership-principles"
            ))

        # Google Questions
        for item in self.GOOGLE_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company="Google",
                principle=None,
                job_role=None,
                difficulty=item["diff"],
                source="google-interviews"
            ))

        # Microsoft Questions
        for item in self.MICROSOFT_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company="Microsoft",
                principle=None,
                job_role=None,
                difficulty=item["diff"],
                source="microsoft-interviews"
            ))

        # Meta Questions
        for item in self.META_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company="Meta",
                principle=None,
                job_role=None,
                difficulty=item["diff"],
                source="meta-interviews"
            ))

        # PM Questions
        for item in self.PM_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company=None,
                principle=None,
                job_role=item.get("role", "Product Manager"),
                difficulty=item["diff"],
                source="pm-interviews"
            ))

        # Data Science Questions
        for item in self.DATA_SCIENCE_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company=None,
                principle=None,
                job_role=item.get("role", "Data Scientist"),
                difficulty=item["diff"],
                source="data-science-interviews"
            ))

        # Consulting Questions
        for item in self.CONSULTING_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company=None,
                principle=None,
                job_role=item.get("role", "Business Analyst"),
                difficulty=item["diff"],
                source="consulting-interviews"
            ))

        # Sales Questions
        for item in self.SALES_QUESTIONS:
            questions.append(CompanyQuestion(
                question_text=item["q"],
                answer_guidance=None,
                category=item["cat"],
                company=None,
                principle=None,
                job_role=item.get("role", "Sales Representative"),
                difficulty=item["diff"],
                source="sales-interviews"
            ))

        return questions


# Test
if __name__ == "__main__":
    loader = CompanyQuestionsLoader()
    questions = loader.load_all()

    print(f"Total company questions: {len(questions)}")

    # Group by company
    company_counts = {}
    for q in questions:
        company = q.company or "General"
        company_counts[company] = company_counts.get(company, 0) + 1

    print("\nBy company:")
    for company, count in sorted(company_counts.items(), key=lambda x: -x[1]):
        print(f"  {company}: {count}")

    # Group by role
    role_counts = {}
    for q in questions:
        role = q.job_role or "General"
        role_counts[role] = role_counts.get(role, 0) + 1

    print("\nBy role:")
    for role, count in sorted(role_counts.items(), key=lambda x: -x[1]):
        print(f"  {role}: {count}")
