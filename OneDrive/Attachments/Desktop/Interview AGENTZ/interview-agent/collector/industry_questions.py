"""
Comprehensive Industry-Specific Interview Questions
Covers ALL major industries with role-specific technical and behavioral questions
Based on real interview patterns and professional standards
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class IndustryQuestion:
    question_text: str
    industry: str
    job_role: str
    category: str  # behavioral, technical, situational
    difficulty: int  # 1-5
    follow_ups: list = field(default_factory=list)
    probes: list = field(default_factory=list)  # For incomplete answers
    what_interviewer_looks_for: str = ""
    red_flags: list = field(default_factory=list)
    ideal_answer_elements: list = field(default_factory=list)
    time_to_answer_seconds: int = 120


class IndustryQuestionsLoader:
    """
    Comprehensive questions for ALL major industries
    Based on industry standards, professional certifications, and real interview patterns
    """

    # ===========================================
    # HEALTHCARE & MEDICAL
    # ===========================================
    HEALTHCARE = [
        # Nursing
        {
            "q": "Tell me about a time you had to deal with a difficult patient or family member.",
            "role": "Nurse", "cat": "behavioral", "diff": 3,
            "looks_for": "Empathy, de-escalation skills, maintaining professionalism under stress",
            "follow_ups": ["How did you maintain your composure?", "What was the outcome?"],
            "probes": ["What specifically did you say to them?", "How did you feel during the interaction?"],
            "ideal": ["Showed empathy first", "Used active listening", "Found root cause of frustration", "Followed up appropriately"]
        },
        {
            "q": "Describe a situation where you had to make a quick clinical decision.",
            "role": "Nurse", "cat": "situational", "diff": 4,
            "looks_for": "Clinical judgment, ability to prioritize, following protocols while using judgment",
            "follow_ups": ["What information did you base your decision on?", "Would you do anything differently?"],
            "ideal": ["Assessed situation quickly", "Prioritized patient safety", "Communicated with team", "Documented appropriately"]
        },
        {
            "q": "How do you handle the emotional stress of working with critically ill patients?",
            "role": "Nurse", "cat": "behavioral", "diff": 3,
            "looks_for": "Self-awareness, healthy coping mechanisms, professional boundaries",
            "ideal": ["Has specific coping strategies", "Maintains work-life balance", "Seeks support when needed"]
        },

        # Physicians
        {
            "q": "Tell me about a diagnostic challenge you faced and how you approached it.",
            "role": "Physician", "cat": "technical", "diff": 4,
            "looks_for": "Clinical reasoning, systematic approach, collaboration",
            "follow_ups": ["What differential diagnoses did you consider?", "How did you rule out alternatives?"],
            "ideal": ["Systematic differential diagnosis", "Evidence-based approach", "Consulted specialists when appropriate"]
        },
        {
            "q": "Describe a time you had to deliver bad news to a patient or family.",
            "role": "Physician", "cat": "behavioral", "diff": 4,
            "looks_for": "Compassion, communication skills, emotional intelligence",
            "ideal": ["Used SPIKES or similar protocol", "Showed empathy", "Allowed time for questions", "Provided support resources"]
        },

        # Medical Administration
        {
            "q": "How would you improve patient flow in a busy emergency department?",
            "role": "Healthcare Administrator", "cat": "situational", "diff": 4,
            "looks_for": "Systems thinking, data-driven approach, stakeholder management",
            "ideal": ["Analyze current bottlenecks", "Engage frontline staff", "Implement measurable changes", "Monitor outcomes"]
        },
    ]

    # ===========================================
    # FINANCE & BANKING
    # ===========================================
    FINANCE = [
        # Investment Banking
        {
            "q": "Walk me through a DCF analysis.",
            "role": "Investment Banking Analyst", "cat": "technical", "diff": 3,
            "looks_for": "Technical knowledge, ability to explain complex concepts",
            "follow_ups": ["What discount rate would you use?", "How do you calculate terminal value?"],
            "ideal": ["Project free cash flows", "Calculate WACC", "Discount to present value", "Add terminal value", "Explain assumptions"]
        },
        {
            "q": "Tell me about a deal you worked on and your specific contribution.",
            "role": "Investment Banking Analyst", "cat": "behavioral", "diff": 3,
            "looks_for": "Deal experience, ability to articulate value-add, teamwork",
            "follow_ups": ["What was the most challenging aspect?", "What would you do differently?"],
        },
        {
            "q": "How would you value a company with negative earnings?",
            "role": "Investment Banking Analyst", "cat": "technical", "diff": 4,
            "looks_for": "Flexibility in valuation approaches, understanding of different methodologies",
            "ideal": ["Revenue multiples", "Comparable transactions", "DCF with path to profitability", "Asset-based valuation"]
        },

        # Financial Analyst
        {
            "q": "Describe a financial model you built and how you validated its accuracy.",
            "role": "Financial Analyst", "cat": "technical", "diff": 3,
            "looks_for": "Modeling skills, attention to detail, quality control",
            "ideal": ["Clear structure", "Sensitivity analysis", "Error checking", "Peer review"]
        },
        {
            "q": "How do you explain complex financial data to non-finance stakeholders?",
            "role": "Financial Analyst", "cat": "behavioral", "diff": 3,
            "looks_for": "Communication skills, ability to simplify without losing accuracy",
            "ideal": ["Use visuals", "Focus on business impact", "Avoid jargon", "Check for understanding"]
        },

        # Accounting
        {
            "q": "Walk me through the three financial statements and how they connect.",
            "role": "Accountant", "cat": "technical", "diff": 2,
            "looks_for": "Fundamental accounting knowledge",
            "ideal": ["Income statement flows to retained earnings", "Balance sheet balances", "Cash flow reconciles net income to cash"]
        },
        {
            "q": "Tell me about a time you found a significant error in financial records.",
            "role": "Accountant", "cat": "behavioral", "diff": 3,
            "looks_for": "Attention to detail, integrity, problem-solving",
            "follow_ups": ["How did you discover it?", "What was the impact?", "How did you communicate it?"],
        },

        # Risk Management
        {
            "q": "How would you assess and mitigate credit risk for a large corporate client?",
            "role": "Risk Manager", "cat": "technical", "diff": 4,
            "looks_for": "Risk assessment framework, quantitative skills, business judgment",
            "ideal": ["Financial analysis", "Industry analysis", "Collateral evaluation", "Covenant structuring"]
        },
    ]

    # ===========================================
    # LEGAL
    # ===========================================
    LEGAL = [
        {
            "q": "Tell me about a complex legal matter you handled and how you approached it.",
            "role": "Attorney", "cat": "behavioral", "diff": 4,
            "looks_for": "Legal reasoning, research skills, client management",
            "follow_ups": ["What was your research process?", "How did you advise the client?"],
            "ideal": ["Thorough research", "Clear analysis", "Practical recommendations", "Client communication"]
        },
        {
            "q": "Describe a situation where you had to manage competing client demands.",
            "role": "Attorney", "cat": "behavioral", "diff": 3,
            "looks_for": "Time management, prioritization, communication",
            "ideal": ["Set expectations", "Prioritized by urgency/importance", "Communicated proactively"]
        },
        {
            "q": "How do you stay current with changes in your area of law?",
            "role": "Attorney", "cat": "general", "diff": 2,
            "looks_for": "Commitment to professional development, curiosity",
            "ideal": ["Legal publications", "CLEs", "Professional associations", "Peer discussions"]
        },
        {
            "q": "Tell me about a time you had to deliver unfavorable legal advice to a client.",
            "role": "Attorney", "cat": "behavioral", "diff": 4,
            "looks_for": "Client management, communication, professionalism",
            "ideal": ["Clear explanation", "Alternative options", "Managed expectations", "Maintained relationship"]
        },

        # Paralegal
        {
            "q": "Describe your process for organizing a complex case file.",
            "role": "Paralegal", "cat": "technical", "diff": 3,
            "looks_for": "Organization skills, attention to detail, systems thinking",
            "ideal": ["Consistent naming conventions", "Clear indexing", "Easy retrieval", "Version control"]
        },
    ]

    # ===========================================
    # EDUCATION
    # ===========================================
    EDUCATION = [
        # Teachers
        {
            "q": "Tell me about a time you had to differentiate instruction for diverse learners.",
            "role": "Teacher", "cat": "behavioral", "diff": 3,
            "looks_for": "Pedagogical knowledge, flexibility, student-centered approach",
            "follow_ups": ["How did you assess their needs?", "What strategies did you use?"],
            "ideal": ["Assessed learning styles", "Multiple modalities", "Flexible grouping", "Ongoing assessment"]
        },
        {
            "q": "How do you handle a student who is consistently disruptive?",
            "role": "Teacher", "cat": "situational", "diff": 3,
            "looks_for": "Classroom management, relationship building, problem-solving",
            "ideal": ["Build relationship first", "Understand root cause", "Clear expectations", "Involve support when needed"]
        },
        {
            "q": "Describe your approach to parent communication.",
            "role": "Teacher", "cat": "behavioral", "diff": 2,
            "looks_for": "Communication skills, professionalism, partnership mindset",
            "ideal": ["Regular updates", "Positive and constructive", "Two-way communication", "Cultural sensitivity"]
        },
        {
            "q": "How do you use data to inform your instruction?",
            "role": "Teacher", "cat": "technical", "diff": 3,
            "looks_for": "Data literacy, continuous improvement, evidence-based practice",
            "ideal": ["Formative assessment", "Track progress", "Adjust instruction", "Individual interventions"]
        },

        # School Administration
        {
            "q": "How would you handle a conflict between a teacher and parent?",
            "role": "School Administrator", "cat": "situational", "diff": 4,
            "looks_for": "Mediation skills, fairness, communication",
            "ideal": ["Listen to both sides", "Find common ground", "Focus on student", "Document appropriately"]
        },
        {
            "q": "Describe your vision for instructional leadership.",
            "role": "School Administrator", "cat": "behavioral", "diff": 4,
            "looks_for": "Leadership philosophy, vision, practical approach",
            "ideal": ["Clear vision", "Teacher support", "Data-driven", "Continuous improvement"]
        },
    ]

    # ===========================================
    # HOSPITALITY & SERVICE
    # ===========================================
    HOSPITALITY = [
        # Hotel Management
        {
            "q": "Tell me about a time you turned an unhappy guest into a loyal customer.",
            "role": "Hotel Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Service recovery, empathy, problem-solving",
            "follow_ups": ["What was the initial complaint?", "What did you offer?", "Did they return?"],
            "ideal": ["Listened actively", "Apologized sincerely", "Offered appropriate compensation", "Followed up"]
        },
        {
            "q": "How do you motivate a team during a busy season?",
            "role": "Hotel Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Leadership, team motivation, operational awareness",
            "ideal": ["Recognition", "Clear communication", "Support resources", "Lead by example"]
        },

        # Restaurant Management
        {
            "q": "Describe a time you had to handle a food safety issue.",
            "role": "Restaurant Manager", "cat": "situational", "diff": 4,
            "looks_for": "Crisis management, food safety knowledge, decision-making",
            "ideal": ["Immediate containment", "Proper documentation", "Staff communication", "Preventive measures"]
        },
        {
            "q": "How do you manage food costs while maintaining quality?",
            "role": "Restaurant Manager", "cat": "technical", "diff": 3,
            "looks_for": "Financial acumen, operational efficiency, quality focus",
            "ideal": ["Inventory management", "Portion control", "Supplier relationships", "Menu engineering"]
        },

        # Customer Service
        {
            "q": "Give me an example of going above and beyond for a customer.",
            "role": "Customer Service Representative", "cat": "behavioral", "diff": 2,
            "looks_for": "Service orientation, initiative, empathy",
            "ideal": ["Identified need", "Exceeded expectations", "Created positive experience", "Appropriate boundaries"]
        },
        {
            "q": "How do you handle an angry customer who is being unreasonable?",
            "role": "Customer Service Representative", "cat": "situational", "diff": 3,
            "looks_for": "De-escalation, professionalism, boundaries",
            "ideal": ["Stay calm", "Active listening", "Empathize", "Offer solutions within policy", "Know when to escalate"]
        },
    ]

    # ===========================================
    # MANUFACTURING & ENGINEERING
    # ===========================================
    MANUFACTURING = [
        # Industrial Engineering
        {
            "q": "Describe a process improvement you implemented and its impact.",
            "role": "Industrial Engineer", "cat": "behavioral", "diff": 3,
            "looks_for": "Lean/Six Sigma knowledge, data-driven approach, measurable results",
            "follow_ups": ["What methodology did you use?", "How did you measure success?"],
            "ideal": ["Identified waste", "Data analysis", "Stakeholder buy-in", "Quantified results"]
        },
        {
            "q": "How would you approach reducing cycle time on a production line?",
            "role": "Industrial Engineer", "cat": "technical", "diff": 4,
            "looks_for": "Process analysis, problem-solving methodology, practical approach",
            "ideal": ["Value stream mapping", "Identify bottlenecks", "Time studies", "Kaizen events"]
        },

        # Quality Assurance
        {
            "q": "Tell me about a time you identified a quality issue before it reached customers.",
            "role": "Quality Engineer", "cat": "behavioral", "diff": 3,
            "looks_for": "Attention to detail, proactive mindset, systematic approach",
            "ideal": ["Detection method", "Root cause analysis", "Containment", "Prevention"]
        },
        {
            "q": "How do you balance quality requirements with production schedules?",
            "role": "Quality Engineer", "cat": "situational", "diff": 4,
            "looks_for": "Prioritization, communication, risk assessment",
            "ideal": ["Risk-based approach", "Clear communication", "Data-driven decisions", "Escalation when needed"]
        },

        # Operations Management
        {
            "q": "How do you handle an unexpected equipment failure during peak production?",
            "role": "Operations Manager", "cat": "situational", "diff": 4,
            "looks_for": "Crisis management, prioritization, communication",
            "ideal": ["Immediate assessment", "Communication plan", "Workaround options", "Root cause prevention"]
        },
    ]

    # ===========================================
    # RETAIL
    # ===========================================
    RETAIL = [
        {
            "q": "Tell me about a time you exceeded sales targets. What strategies did you use?",
            "role": "Retail Sales Associate", "cat": "behavioral", "diff": 3,
            "looks_for": "Sales skills, initiative, goal orientation",
            "ideal": ["Specific techniques", "Customer relationship building", "Product knowledge", "Measurable results"]
        },
        {
            "q": "How do you handle multiple customers at once during busy periods?",
            "role": "Retail Sales Associate", "cat": "situational", "diff": 2,
            "looks_for": "Multitasking, prioritization, customer awareness",
            "ideal": ["Acknowledge all customers", "Prioritize by need", "Efficient service", "Maintain quality"]
        },
        {
            "q": "Describe your approach to loss prevention.",
            "role": "Retail Manager", "cat": "technical", "diff": 3,
            "looks_for": "Security awareness, training approach, balanced perspective",
            "ideal": ["Staff training", "Awareness without alienating customers", "Process controls", "Data monitoring"]
        },
        {
            "q": "How do you motivate a team to meet sales goals?",
            "role": "Retail Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Leadership, motivation techniques, goal setting",
            "ideal": ["Clear goals", "Recognition", "Coaching", "Lead by example"]
        },
    ]

    # ===========================================
    # CONSTRUCTION & TRADES
    # ===========================================
    CONSTRUCTION = [
        {
            "q": "Describe a project where you had to deal with unexpected site conditions.",
            "role": "Project Manager", "cat": "behavioral", "diff": 4,
            "looks_for": "Problem-solving, adaptability, stakeholder management",
            "follow_ups": ["How did you communicate the changes?", "What was the budget impact?"],
            "ideal": ["Quick assessment", "Solution options", "Stakeholder communication", "Documentation"]
        },
        {
            "q": "How do you ensure safety compliance on your job sites?",
            "role": "Project Manager", "cat": "technical", "diff": 3,
            "looks_for": "Safety commitment, leadership, systematic approach",
            "ideal": ["Daily toolbox talks", "Regular inspections", "Training", "Near-miss reporting"]
        },
        {
            "q": "Tell me about a time you had to manage a subcontractor who wasn't performing.",
            "role": "Project Manager", "cat": "behavioral", "diff": 4,
            "looks_for": "Vendor management, communication, problem-solving",
            "ideal": ["Clear expectations", "Documentation", "Progressive approach", "Backup plan"]
        },

        # Skilled Trades
        {
            "q": "Describe the most challenging installation or repair you've completed.",
            "role": "Electrician", "cat": "technical", "diff": 3,
            "looks_for": "Technical expertise, problem-solving, safety awareness",
            "ideal": ["Technical approach", "Safety considerations", "Problem-solving", "Quality outcome"]
        },
        {
            "q": "How do you stay current with code changes and new technologies?",
            "role": "Electrician", "cat": "general", "diff": 2,
            "looks_for": "Commitment to learning, professionalism",
            "ideal": ["Continuing education", "Code book study", "Industry publications", "Peer learning"]
        },
    ]

    # ===========================================
    # GOVERNMENT & PUBLIC SERVICE
    # ===========================================
    GOVERNMENT = [
        {
            "q": "Describe a time you had to implement a policy you personally disagreed with.",
            "role": "Government Employee", "cat": "behavioral", "diff": 4,
            "looks_for": "Professionalism, duty, appropriate channels for feedback",
            "ideal": ["Professional implementation", "Expressed concerns appropriately", "Followed chain of command"]
        },
        {
            "q": "How do you handle requests for information that may be sensitive?",
            "role": "Government Employee", "cat": "situational", "diff": 3,
            "looks_for": "Understanding of FOIA, privacy, security protocols",
            "ideal": ["Know relevant policies", "Consult when unsure", "Document properly", "Protect sensitive info"]
        },
        {
            "q": "Tell me about a time you had to serve a difficult constituent.",
            "role": "Public Service", "cat": "behavioral", "diff": 3,
            "looks_for": "Customer service in public context, patience, professionalism",
            "ideal": ["Maintained composure", "Found solutions within policy", "De-escalated if needed"]
        },

        # Law Enforcement
        {
            "q": "Describe a situation where you had to make a split-second decision.",
            "role": "Police Officer", "cat": "situational", "diff": 5,
            "looks_for": "Decision-making under pressure, judgment, de-escalation preference",
            "ideal": ["Safety first", "Assessed threat level", "Used appropriate force continuum", "Documented thoroughly"]
        },
        {
            "q": "How do you build trust with the community you serve?",
            "role": "Police Officer", "cat": "behavioral", "diff": 3,
            "looks_for": "Community policing mindset, relationship building",
            "ideal": ["Regular engagement", "Transparency", "Cultural competence", "Accessibility"]
        },
    ]

    # ===========================================
    # NONPROFIT & SOCIAL SERVICES
    # ===========================================
    NONPROFIT = [
        {
            "q": "Tell me about a successful fundraising initiative you led or contributed to.",
            "role": "Nonprofit Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Fundraising skills, relationship building, results orientation",
            "ideal": ["Clear goal", "Donor cultivation", "Multiple channels", "Measurable results"]
        },
        {
            "q": "How do you measure program impact beyond just outputs?",
            "role": "Nonprofit Manager", "cat": "technical", "diff": 4,
            "looks_for": "Outcomes thinking, evaluation skills, data literacy",
            "ideal": ["Logic model", "Outcome indicators", "Data collection", "Continuous improvement"]
        },
        {
            "q": "Describe a time you had to do more with less resources.",
            "role": "Nonprofit Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Resourcefulness, prioritization, creativity",
            "ideal": ["Prioritized impact", "Leveraged partnerships", "Volunteer engagement", "Creative solutions"]
        },

        # Social Work
        {
            "q": "Tell me about a challenging client situation and how you handled it.",
            "role": "Social Worker", "cat": "behavioral", "diff": 4,
            "looks_for": "Clinical skills, ethics, self-care",
            "ideal": ["Client-centered approach", "Appropriate boundaries", "Supervision/consultation", "Self-care"]
        },
        {
            "q": "How do you maintain professional boundaries while being empathetic?",
            "role": "Social Worker", "cat": "behavioral", "diff": 4,
            "looks_for": "Professional boundaries, self-awareness, ethics",
            "ideal": ["Clear boundaries", "Appropriate self-disclosure", "Supervision", "Self-care practices"]
        },
    ]

    # ===========================================
    # REAL ESTATE
    # ===========================================
    REAL_ESTATE = [
        {
            "q": "Tell me about a difficult negotiation you handled successfully.",
            "role": "Real Estate Agent", "cat": "behavioral", "diff": 3,
            "looks_for": "Negotiation skills, client advocacy, problem-solving",
            "ideal": ["Understood all parties' interests", "Creative solutions", "Win-win outcome", "Client satisfaction"]
        },
        {
            "q": "How do you generate leads in a competitive market?",
            "role": "Real Estate Agent", "cat": "technical", "diff": 3,
            "looks_for": "Business development, marketing skills, persistence",
            "ideal": ["Multiple channels", "Relationship building", "Consistent follow-up", "Market knowledge"]
        },
        {
            "q": "Describe a time a deal fell through. What did you learn?",
            "role": "Real Estate Agent", "cat": "behavioral", "diff": 4,
            "looks_for": "Resilience, learning orientation, self-awareness",
            "ideal": ["Honest assessment", "Lessons learned", "Applied changes", "Maintained relationships"]
        },
    ]

    # ===========================================
    # MEDIA & COMMUNICATIONS
    # ===========================================
    MEDIA = [
        {
            "q": "Tell me about a story you broke or a campaign you're most proud of.",
            "role": "Journalist", "cat": "behavioral", "diff": 3,
            "looks_for": "Newsworthiness judgment, persistence, storytelling",
            "ideal": ["Source development", "Verification", "Impact", "Ethical considerations"]
        },
        {
            "q": "How do you verify information from sources?",
            "role": "Journalist", "cat": "technical", "diff": 3,
            "looks_for": "Verification skills, ethics, accuracy commitment",
            "ideal": ["Multiple sources", "Document verification", "On-the-record preference", "Transparency"]
        },
        {
            "q": "Describe a time you faced ethical pressure regarding a story.",
            "role": "Journalist", "cat": "behavioral", "diff": 4,
            "looks_for": "Ethics, integrity, judgment",
            "ideal": ["Clear ethical framework", "Consulted editors", "Protected sources/integrity", "Documented decision"]
        },

        # Public Relations
        {
            "q": "Tell me about a crisis communication situation you managed.",
            "role": "PR Specialist", "cat": "behavioral", "diff": 4,
            "looks_for": "Crisis management, communication skills, composure",
            "ideal": ["Quick response", "Transparent communication", "Stakeholder management", "Recovery plan"]
        },
        {
            "q": "How do you measure the success of a PR campaign?",
            "role": "PR Specialist", "cat": "technical", "diff": 3,
            "looks_for": "Metrics understanding, results orientation",
            "ideal": ["Clear objectives", "Relevant metrics", "Quantitative and qualitative", "Business impact"]
        },
    ]

    # ===========================================
    # TRANSPORTATION & LOGISTICS
    # ===========================================
    LOGISTICS = [
        {
            "q": "Describe a time you optimized a supply chain process.",
            "role": "Supply Chain Manager", "cat": "behavioral", "diff": 4,
            "looks_for": "Analytical skills, process improvement, results",
            "ideal": ["Data analysis", "Root cause identification", "Implementation", "Measurable improvement"]
        },
        {
            "q": "How do you handle a major supply chain disruption?",
            "role": "Supply Chain Manager", "cat": "situational", "diff": 4,
            "looks_for": "Crisis management, contingency planning, communication",
            "ideal": ["Immediate assessment", "Alternative sourcing", "Customer communication", "Prevention planning"]
        },
        {
            "q": "Tell me about a time you had to balance cost reduction with service quality.",
            "role": "Logistics Manager", "cat": "behavioral", "diff": 3,
            "looks_for": "Business acumen, trade-off analysis, stakeholder management",
            "ideal": ["Data-driven analysis", "Stakeholder input", "Balanced solution", "Monitored results"]
        },
    ]

    # ===========================================
    # UNIVERSAL QUESTIONS (All Industries)
    # ===========================================
    UNIVERSAL = [
        # Story-Based (from HBR guidance)
        {
            "q": "Tell me about a time you rescued a project or initiative that was failing.",
            "role": None, "cat": "behavioral", "diff": 4,
            "looks_for": "Problem-solving, leadership, resilience",
            "follow_ups": ["What obstacles did you face?", "How did you get buy-in?"],
            "probes": ["What specifically did you do?", "What was the result?"],
            "ideal": ["Clear situation", "Specific actions", "Measurable results", "Lessons learned"]
        },
        {
            "q": "Describe a challenge you faced and what you learned from it.",
            "role": None, "cat": "behavioral", "diff": 3,
            "looks_for": "Self-awareness, growth mindset, authenticity",
            "follow_ups": ["How has that learning shaped your approach since?"],
            "ideal": ["Genuine challenge (not humble brag)", "Honest reflection", "Applied learning"]
        },
        {
            "q": "Tell me about a time you had to influence without authority.",
            "role": None, "cat": "behavioral", "diff": 4,
            "looks_for": "Influence skills, relationship building, persuasion",
            "ideal": ["Built relationships", "Found shared interests", "Used data/evidence", "Achieved outcome"]
        },
        {
            "q": "Describe a situation where you had to adapt quickly to change.",
            "role": None, "cat": "behavioral", "diff": 3,
            "looks_for": "Adaptability, resilience, positive attitude",
            "ideal": ["Acknowledged the change", "Focused on what could control", "Found opportunity", "Helped others adapt"]
        },
        {
            "q": "Tell me about a time you received feedback that was hard to hear.",
            "role": None, "cat": "behavioral", "diff": 4,
            "looks_for": "Coachability, self-awareness, growth",
            "follow_ups": ["How did you respond?", "What changed as a result?"],
            "ideal": ["Listened without defensiveness", "Asked clarifying questions", "Made changes", "Followed up"]
        },

        # Career/Motivation
        {
            "q": "Why are you looking to leave your current role?",
            "role": None, "cat": "general", "diff": 3,
            "looks_for": "Professionalism, motivation, honesty",
            "red_flags": ["Badmouthing current employer", "Vague answers", "Only about money"],
            "ideal": ["Professional and positive", "Growth-focused", "Honest without negativity"]
        },
        {
            "q": "Where do you see yourself in five years?",
            "role": None, "cat": "general", "diff": 2,
            "looks_for": "Ambition, self-awareness, alignment with role",
            "ideal": ["Realistic ambition", "Connection to this role", "Growth mindset"]
        },
        {
            "q": "What motivates you in your work?",
            "role": None, "cat": "general", "diff": 2,
            "looks_for": "Self-awareness, cultural fit, authenticity",
            "ideal": ["Specific and genuine", "Aligns with role", "Beyond just compensation"]
        },
    ]

    def load_all(self) -> list[IndustryQuestion]:
        """Load all industry questions"""
        questions = []

        industry_sets = [
            (self.HEALTHCARE, "Healthcare"),
            (self.FINANCE, "Finance"),
            (self.LEGAL, "Legal"),
            (self.EDUCATION, "Education"),
            (self.HOSPITALITY, "Hospitality"),
            (self.MANUFACTURING, "Manufacturing"),
            (self.RETAIL, "Retail"),
            (self.CONSTRUCTION, "Construction"),
            (self.GOVERNMENT, "Government"),
            (self.NONPROFIT, "Nonprofit"),
            (self.REAL_ESTATE, "Real Estate"),
            (self.MEDIA, "Media"),
            (self.LOGISTICS, "Logistics"),
            (self.UNIVERSAL, "Universal"),
        ]

        for q_set, industry in industry_sets:
            for item in q_set:
                questions.append(IndustryQuestion(
                    question_text=item["q"],
                    industry=industry,
                    job_role=item.get("role") or "General",
                    category=item.get("cat", "behavioral"),
                    difficulty=item.get("diff", 3),
                    follow_ups=item.get("follow_ups", []),
                    probes=item.get("probes", []),
                    what_interviewer_looks_for=item.get("looks_for", ""),
                    red_flags=item.get("red_flags", []),
                    ideal_answer_elements=item.get("ideal", []),
                    time_to_answer_seconds=item.get("time", 120)
                ))

        return questions


# Test
if __name__ == "__main__":
    loader = IndustryQuestionsLoader()
    questions = loader.load_all()

    print(f"Total industry questions: {len(questions)}")

    # Group by industry
    industry_counts = {}
    for q in questions:
        industry_counts[q.industry] = industry_counts.get(q.industry, 0) + 1

    print("\nBy industry:")
    for ind, count in sorted(industry_counts.items(), key=lambda x: -x[1]):
        print(f"  {ind}: {count}")

    # Sample with rich metadata
    print("\nSample question with full metadata:")
    sample = questions[0]
    print(f"  Q: {sample.question_text}")
    print(f"  Industry: {sample.industry}")
    print(f"  Role: {sample.job_role}")
    print(f"  Looks for: {sample.what_interviewer_looks_for}")
    print(f"  Follow-ups: {sample.follow_ups}")
    print(f"  Ideal elements: {sample.ideal_answer_elements}")
