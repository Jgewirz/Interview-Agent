"""
External Resources Loader
Loads interview knowledge from web-researched content into the database

Sources researched:
- System Design Primer (GitHub)
- Tech Interview Handbook (GitHub)
- Awesome Behavioral Interviews (GitHub)
- Mergers & Inquisitions (IB interviews)
- PrepLounge (Case interviews)
- DesignGurus (System Design)
- Data Science Interview Resources (GitHub)
- Product School (PM interviews)
- InterviewQuery (Data Science)
- Teacher/Education interview guides
- Sales/SDR interview resources
"""

import os
import json
import asyncio
from dataclasses import dataclass, field
from typing import Optional
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


@dataclass
class InterviewKnowledge:
    """Knowledge article for interview preparation"""
    slug: str
    title: str
    knowledge_type: str  # framework, technique, evaluation, preparation, structure, best_practice, company_specific
    summary: str
    content: str
    applies_to: list = field(default_factory=list)
    job_roles: list = field(default_factory=list)
    key_points: list = field(default_factory=list)
    examples: list = field(default_factory=list)
    source: str = "web-research"
    source_url: str = ""


@dataclass
class InterviewQuestion:
    """Interview question for direct insertion"""
    question_text: str
    question_type: str  # behavioral, technical, situational, general
    difficulty: int
    tags: list = field(default_factory=list)
    context: str = ""
    follow_up_questions: list = field(default_factory=list)
    source: str = "web-research"


# ==============================================================================
# SYSTEM DESIGN KNOWLEDGE
# ==============================================================================

SYSTEM_DESIGN_KNOWLEDGE = [
    InterviewKnowledge(
        slug="system-design-cap-theorem",
        title="CAP Theorem: Consistency, Availability, Partition Tolerance",
        knowledge_type="framework",
        summary="Distributed systems must choose two of three guarantees: Consistency, Availability, and Partition Tolerance.",
        content="""The CAP theorem is fundamental to distributed systems design.

**The Three Guarantees:**
- **Consistency**: Every read receives the most recent write
- **Availability**: Every request receives a response (not error)
- **Partition Tolerance**: System continues despite network failures

**Trade-off Patterns:**
- **CP Systems** (Consistency + Partition Tolerance): Sacrifice availability for atomic reads/writes. Use when data accuracy is critical.
- **AP Systems** (Availability + Partition Tolerance): Allow eventual consistency for continued operation. Use when uptime is critical.

**Real-World Examples:**
- CP: Banking systems, inventory management
- AP: Social media feeds, caching layers

**Interview Tip**: When discussing any distributed system, explicitly state which CAP trade-offs you're making and why.""",
        applies_to=["technical", "candidate", "system_design"],
        job_roles=["software_eng", "sre", "backend_eng"],
        key_points=[
            "CP systems prioritize accuracy over availability",
            "AP systems enable eventual consistency",
            "Network partitions are inevitable in distributed systems",
            "Always explain your CAP trade-off choice"
        ],
        examples=[
            "Banking: CP - can't allow inconsistent account balances",
            "Social feed: AP - slight delay in showing new posts is acceptable"
        ],
        source="system-design-primer",
        source_url="https://github.com/donnemartin/system-design-primer"
    ),

    InterviewKnowledge(
        slug="system-design-load-balancing",
        title="Load Balancing Strategies",
        knowledge_type="technique",
        summary="Distribute requests across servers to prevent overload and eliminate single points of failure.",
        content="""Load balancers are essential for scalable systems.

**Layer 4 vs Layer 7:**
- **Layer 4**: Routes based on transport layer (IP/port). Faster but less intelligent.
- **Layer 7**: Routes based on application layer (headers, content). More flexible but slightly slower.

**Algorithms:**
- Round Robin: Requests distributed sequentially
- Weighted Round Robin: Servers get traffic proportional to capacity
- Least Connections: Routes to server with fewest active connections
- IP Hash: Same client always routes to same server (session affinity)
- Least Response Time: Routes to fastest responding server

**High Availability Patterns:**
- Active-Passive: Standby server takes over via IP assumption on failure
- Active-Active: Both servers manage traffic simultaneously

**Interview Tip**: Discuss health checks, failure detection, and how the load balancer itself avoids being a single point of failure.""",
        applies_to=["technical", "system_design"],
        job_roles=["software_eng", "sre", "backend_eng", "devops"],
        key_points=[
            "Layer 4 is faster, Layer 7 is smarter",
            "Choose algorithm based on workload characteristics",
            "Load balancer must not become single point of failure",
            "Health checks are critical for automatic failover"
        ],
        examples=[
            "Stateless API: Use round robin or least connections",
            "Shopping cart: Use IP hash for session stickiness"
        ],
        source="system-design-primer",
        source_url="https://github.com/donnemartin/system-design-primer"
    ),

    InterviewKnowledge(
        slug="system-design-caching",
        title="Caching Strategies and Patterns",
        knowledge_type="technique",
        summary="Store frequently accessed data for faster retrieval, reducing database load and improving latency.",
        content="""Caching is crucial for performance optimization.

**Cache Placement:**
- Client-side (browser/OS caching)
- CDN (static content at edge locations)
- Reverse proxy (Varnish, Nginx)
- Application layer (Redis, Memcached)
- Database query cache

**Update Patterns:**

**Cache-Aside (Lazy Loading):**
- Application reads from cache first
- On miss, load from DB, store in cache
- Pros: Only requested data cached, resilient to cache failures
- Cons: First request always slow, potential stale data

**Write-Through:**
- Write to cache AND database synchronously
- Pros: Cache never stale
- Cons: Higher write latency, unused data may be cached

**Write-Behind (Write-Back):**
- Write to cache, async write to database
- Pros: Low write latency
- Cons: Risk of data loss on cache failure

**Refresh-Ahead:**
- Automatically refresh before expiration
- Pros: Consistent low latency
- Cons: Complex to implement

**Eviction Policies:**
- LRU (Least Recently Used): Most common
- LFU (Least Frequently Used): Good for stable access patterns
- FIFO: Simple but often suboptimal
- TTL (Time To Live): Time-based expiration""",
        applies_to=["technical", "system_design"],
        job_roles=["software_eng", "backend_eng"],
        key_points=[
            "Cache-aside is most common for read-heavy workloads",
            "Write-through prevents stale data but adds latency",
            "Always have cache invalidation strategy",
            "LRU is default choice for most use cases"
        ],
        examples=[
            "User profile: Cache-aside with 1-hour TTL",
            "Session data: Write-through for consistency"
        ],
        source="system-design-primer",
        source_url="https://github.com/donnemartin/system-design-primer"
    ),

    InterviewKnowledge(
        slug="system-design-database-scaling",
        title="Database Scaling: Replication, Sharding, and Federation",
        knowledge_type="technique",
        summary="Scale databases through replication for reads, sharding for writes, and federation for isolation.",
        content="""Database scaling is often the bottleneck in system design.

**Replication Patterns:**

**Master-Slave:**
- Master handles reads and writes
- Slaves replicate data, handle read queries
- Pros: Simple, good read scaling
- Cons: Master is bottleneck for writes, replication lag

**Master-Master:**
- Multiple masters coordinate writes
- Pros: High availability, write scaling
- Cons: Complex conflict resolution, consistency challenges

**Sharding (Horizontal Partitioning):**
Distribute data across databases by subset.

**Sharding Strategies:**
- Range-based: e.g., users A-M on shard 1, N-Z on shard 2
- Hash-based: hash(user_id) % num_shards
- Directory-based: Lookup table maps data to shards

**Challenges:**
- Cross-shard queries are expensive
- Rebalancing is complex
- Referential integrity across shards is difficult

**Federation (Functional Partitioning):**
Separate databases by function (users, products, orders).

**Pros:**
- Smaller databases
- Independent scaling
- Failure isolation

**Cons:**
- Join across databases is complex
- Distributed transactions are hard

**Denormalization:**
Duplicate data to avoid expensive joins.
Trade storage for read performance.""",
        applies_to=["technical", "system_design"],
        job_roles=["software_eng", "data_eng", "backend_eng"],
        key_points=[
            "Master-slave scales reads, not writes",
            "Sharding is complex but necessary at scale",
            "Choose sharding key carefully - it's hard to change",
            "Federation provides isolation and independent scaling"
        ],
        examples=[
            "Social media: Shard by user_id",
            "E-commerce: Federate users, products, orders"
        ],
        source="system-design-primer",
        source_url="https://github.com/donnemartin/system-design-primer"
    ),

    InterviewKnowledge(
        slug="system-design-interview-framework",
        title="System Design Interview: 4-Step Framework",
        knowledge_type="structure",
        summary="A structured approach to tackle any system design question: Requirements, High-Level Design, Deep Dive, Scale.",
        content="""Follow this framework for any system design interview.

**Step 1: Clarify Requirements (3-5 minutes)**
- Functional requirements: What does the system do?
- Non-functional requirements: Scale, latency, consistency needs
- Constraints: Budget, team size, timeline
- Ask clarifying questions - don't assume!

**Step 2: High-Level Design (10-15 minutes)**
- Sketch main components
- Show data flow between them
- Identify APIs and interfaces
- Make trade-off decisions explicit

**Step 3: Deep Dive Core Components (15-20 minutes)**
- Pick 2-3 critical components
- Discuss data structures and algorithms
- Address edge cases
- Explain your choices

**Step 4: Scale and Address Bottlenecks (5-10 minutes)**
- Add load balancers, caching, sharding
- Discuss failure handling
- Calculate back-of-envelope numbers
- Identify monitoring and alerting needs

**Key Numbers to Know:**
- L1 cache: 0.5 ns
- Main memory: 100 ns
- SSD read: 150 μs
- HDD seek: 10 ms
- Datacenter round trip: 500 μs
- Inter-datacenter: 150 ms""",
        applies_to=["technical", "candidate", "system_design"],
        job_roles=["software_eng", "backend_eng", "sre"],
        key_points=[
            "Always clarify requirements first",
            "Draw diagrams - visual communication is key",
            "Make trade-offs explicit and justified",
            "Know your latency numbers"
        ],
        examples=[
            "Design Twitter: Focus on timeline generation and fan-out",
            "Design URL shortener: Focus on hash collision and analytics"
        ],
        source="system-design-primer",
        source_url="https://github.com/donnemartin/system-design-primer"
    ),
]


# ==============================================================================
# BEHAVIORAL INTERVIEW KNOWLEDGE
# ==============================================================================

BEHAVIORAL_KNOWLEDGE = [
    InterviewKnowledge(
        slug="star-method-framework",
        title="STAR Method: Structured Behavioral Responses",
        knowledge_type="framework",
        summary="Structure behavioral answers with Situation, Task, Action, Result for clear, impactful responses.",
        content="""The STAR method is the gold standard for behavioral interviews.

**S - Situation (10-15% of answer)**
- Set the scene with specific context
- Include relevant details: company, team, timeline
- Make it concrete, not hypothetical

**T - Task (10-15% of answer)**
- What was YOUR specific responsibility?
- What goal were you trying to achieve?
- What were the stakes/constraints?

**A - Action (60-70% of answer)**
- Focus on YOUR actions, not the team's
- Be specific: "I did X" not "We did Y"
- Explain your reasoning
- Show initiative and ownership

**R - Result (15-20% of answer)**
- Quantify outcomes when possible
- Include both tangible and intangible results
- What did you learn?
- Would you do anything differently?

**Common Mistakes to Avoid:**
- Too much situation, not enough action
- Using "we" instead of "I"
- Vague or hypothetical answers
- Not having a clear result
- Story doesn't match the question asked""",
        applies_to=["behavioral", "candidate"],
        job_roles=[],  # Applies to all roles
        key_points=[
            "Spend 60-70% on Action - this is where you shine",
            "Use 'I' statements to show YOUR contribution",
            "Always include a measurable result",
            "Prepare 8-10 versatile stories"
        ],
        examples=[
            "Good: 'I led a team of 4 engineers to deliver the project 2 weeks early, reducing infrastructure costs by $50K/month'",
            "Bad: 'We worked together and got it done on time'"
        ],
        source="awesome-behavioral-interviews",
        source_url="https://github.com/ashishps1/awesome-behavioral-interviews"
    ),

    InterviewKnowledge(
        slug="behavioral-competency-areas",
        title="Core Competency Areas in Behavioral Interviews",
        knowledge_type="preparation",
        summary="Prepare stories that demonstrate these key competencies tested in behavioral interviews.",
        content="""Interviewers assess these core competencies through behavioral questions.

**Leadership & Influence:**
- Leading without authority
- Driving team alignment
- Making difficult decisions
- Handling resistance

**Questions:** "Tell me about a time you led a team" / "How do you influence stakeholders?"

**Problem Solving & Judgment:**
- Analyzing complex situations
- Making decisions with incomplete info
- Prioritizing effectively
- Creative solutions

**Questions:** "Describe a difficult problem you solved" / "Tell me about a time you made a mistake"

**Communication & Collaboration:**
- Cross-functional work
- Giving/receiving feedback
- Conflict resolution
- Building relationships

**Questions:** "How do you handle disagreements?" / "Tell me about working with difficult people"

**Adaptability & Growth:**
- Handling ambiguity
- Learning from failure
- Adapting to change
- Self-improvement

**Questions:** "Tell me about handling unexpected change" / "What feedback have you received?"

**Results Orientation:**
- Delivering under pressure
- Meeting commitments
- Exceeding expectations
- Persistence

**Questions:** "Tell me about exceeding a goal" / "Describe working under tight deadline" """,
        applies_to=["behavioral", "candidate"],
        job_roles=[],
        key_points=[
            "Prepare at least 2 stories for each competency",
            "Stories should show growth and learning",
            "Adapt the same story for different questions",
            "Include both successes and failures"
        ],
        examples=[],
        source="awesome-behavioral-interviews",
        source_url="https://github.com/ashishps1/awesome-behavioral-interviews"
    ),
]


# ==============================================================================
# CASE INTERVIEW KNOWLEDGE (CONSULTING)
# ==============================================================================

CASE_INTERVIEW_KNOWLEDGE = [
    InterviewKnowledge(
        slug="case-interview-types",
        title="Case Interview Types: Market Sizing to M&A",
        knowledge_type="structure",
        summary="Six primary case types in consulting interviews: Market Sizing, Market Entry, Growth Strategy, M&A, Valuation, Profitability.",
        content="""Understanding case types helps you structure your approach.

**1. Market Sizing**
- Estimate market size with logical assumptions
- Example: "How many golf balls fit in a school bus?"
- Approach: Break down into components, show your math

**2. Market Entry**
- Should company X enter market Y?
- Assess: Market attractiveness, competitive landscape, company capabilities, entry barriers
- Use Porter's Five Forces

**3. Growth Strategy**
- How can company X increase revenue?
- Consider: Organic vs inorganic, new products vs markets
- Use Ansoff Matrix: Market penetration, development, product development, diversification

**4. Profitability Cases (Most Common)**
- Revenue declining or costs increasing?
- Structure: Revenue (price x volume) and Costs (fixed + variable)
- Identify root cause before recommending solutions

**5. M&A Cases**
- Should company X acquire company Y?
- Assess: Strategic fit, financial value, synergies, integration risks
- Calculate: Standalone value + synergies - integration costs

**6. Valuation**
- What is company X worth?
- Methods: DCF, comparable companies, precedent transactions
- Know key drivers of value""",
        applies_to=["candidate", "case_interview"],
        job_roles=["consultant", "strategy", "mba"],
        key_points=[
            "Profitability cases are most common - master them",
            "Always clarify the objective before structuring",
            "Show your math clearly in market sizing",
            "Use frameworks as starting points, not rigid templates"
        ],
        examples=[
            "Market Entry: Use 3C's (Company, Customers, Competition)",
            "Profitability: Split into Revenue and Cost buckets"
        ],
        source="preplounge",
        source_url="https://www.preplounge.com/en/case-interview-basics"
    ),

    InterviewKnowledge(
        slug="case-interview-frameworks",
        title="Case Interview Frameworks: Porter's, SWOT, Issue Trees",
        knowledge_type="framework",
        summary="Key strategic frameworks for structuring case interview analysis: Porter's Five Forces, SWOT, Issue Trees, and more.",
        content="""Use these frameworks as tools, not rigid templates.

**Porter's Five Forces** (Industry Analysis)
1. Threat of new entrants
2. Bargaining power of suppliers
3. Bargaining power of buyers
4. Threat of substitutes
5. Competitive rivalry

**SWOT Analysis** (Strategic Positioning)
- Strengths: Internal advantages
- Weaknesses: Internal limitations
- Opportunities: External favorable factors
- Threats: External risks

**Issue Tree** (Problem Decomposition)
- Break complex problems into MECE components
- MECE = Mutually Exclusive, Collectively Exhaustive
- Each branch should be independent and complete

**Pyramid Principle** (Communication)
- Start with answer/recommendation
- Support with key arguments
- Provide supporting details

**BCG Matrix** (Portfolio Analysis)
- Stars: High growth, high share - invest
- Cash Cows: Low growth, high share - harvest
- Question Marks: High growth, low share - analyze
- Dogs: Low growth, low share - divest

**3C Framework** (Business Analysis)
- Company: Capabilities, resources
- Customers: Segments, needs
- Competition: Landscape, positioning

**Interview Tip**: Customize frameworks to the case. Interviewers can tell when you're forcing a framework.""",
        applies_to=["candidate", "case_interview"],
        job_roles=["consultant", "strategy", "mba"],
        key_points=[
            "MECE thinking is fundamental - practice it",
            "Adapt frameworks to specific case context",
            "Pyramid Principle: Lead with the answer",
            "Don't memorize - understand when each applies"
        ],
        examples=[],
        source="preplounge",
        source_url="https://www.preplounge.com/en/case-interview-basics"
    ),
]


# ==============================================================================
# FINANCE INTERVIEW KNOWLEDGE
# ==============================================================================

FINANCE_KNOWLEDGE = [
    InterviewKnowledge(
        slug="ib-interview-question-types",
        title="Investment Banking Interview: Four Question Types",
        knowledge_type="structure",
        summary="IB interviews test four areas: Your Story, Fit/Behavioral, Deal/Market Knowledge, and Technical Finance.",
        content="""Investment banking interviews follow a consistent structure.

**1. Your Story (10-15 minutes)**
- "Walk me through your resume"
- "Tell me about yourself"
- Structure: Past → Present → Future
- Show progression and logical career path

**2. Fit Questions (15-20 minutes)**
- "Why investment banking?"
- "Why this firm specifically?"
- "Strengths and weaknesses"
- Must show genuine interest and research

**3. Deal/Market Discussions (10-15 minutes)**
- "Tell me about a deal you've followed"
- Discuss recent M&A, IPOs, market trends
- Show you read WSJ/FT and understand markets
- Have 2-3 deals prepared to discuss

**4. Technical Questions (30-60 minutes)**
- Accounting fundamentals
- Valuation methods (DCF, comps, precedents)
- Enterprise vs Equity Value
- M&A and LBO concepts

**Preparation Timeline:**
- Story/Fit: 1-2 days
- Deal discussions: 2-3 weeks
- **Technical: 2-3 months minimum**

Technical cannot be crammed. Start early.""",
        applies_to=["candidate", "technical"],
        job_roles=["ib_analyst", "finance", "pe"],
        key_points=[
            "Technical prep requires 2-3 months minimum",
            "Have 2-3 recent deals ready to discuss",
            "'Why banking' must be genuine and specific",
            "Brain teasers are relatively unimportant"
        ],
        examples=[],
        source="mergers-inquisitions",
        source_url="https://www.mergersandinquisitions.com/investment-banking-interview-questions-and-answers/"
    ),

    InterviewKnowledge(
        slug="enterprise-vs-equity-value",
        title="Enterprise Value vs Equity Value",
        knowledge_type="technique",
        summary="Understanding the difference between Enterprise Value (to all investors) and Equity Value (to equity investors only).",
        content="""This is perhaps the most fundamental concept in finance interviews.

**Equity Value:**
- Value of company's assets to EQUITY investors only
- Also called Market Cap = Share Price × Shares Outstanding
- What equity holders would receive if company liquidated

**Enterprise Value:**
- Value of company's CORE BUSINESS assets to ALL investors
- EV = Equity Value + Debt + Preferred Stock + Minority Interest - Cash
- What it would cost to acquire the whole business

**Why the Difference Matters:**

**Use Enterprise Value When:**
- Comparing companies with different capital structures
- Calculating EBITDA multiples
- Valuing core business operations

**Use Equity Value When:**
- Looking at P/E ratios
- Calculating returns to shareholders
- Valuing equity specifically

**Key Relationships:**
- Enterprise Value metrics (EV/EBITDA, EV/Revenue) are capital structure neutral
- Equity Value metrics (P/E, P/B) reflect impact of debt

**Common Interview Question:**
"If a company has $100M equity, $50M debt, $20M cash, what's the EV?"
Answer: $100M + $50M - $20M = $130M""",
        applies_to=["technical"],
        job_roles=["ib_analyst", "finance", "pe", "equity_research"],
        key_points=[
            "EV = value of core business to all capital providers",
            "Equity Value = value to equity holders only",
            "Add debt, subtract cash for EV calculation",
            "Use EV multiples when comparing different cap structures"
        ],
        examples=[
            "EV/EBITDA: Compares operating performance across capital structures",
            "P/E: Reflects equity returns including leverage effects"
        ],
        source="mergers-inquisitions",
        source_url="https://www.mergersandinquisitions.com/investment-banking-interview-questions-and-answers/"
    ),

    InterviewKnowledge(
        slug="dcf-wacc-overview",
        title="DCF Valuation and WACC",
        knowledge_type="technique",
        summary="Discounted Cash Flow analysis projects future cash flows and discounts them using WACC to determine company value.",
        content="""DCF is a fundamental valuation methodology.

**DCF Overview:**
1. Project unlevered free cash flows (5-10 years)
2. Calculate terminal value
3. Discount all cash flows to present using WACC
4. Sum = Enterprise Value

**Unlevered Free Cash Flow:**
EBIT × (1 - Tax Rate)
+ D&A
- CapEx
- Change in Working Capital

**Terminal Value Methods:**
- Gordon Growth: FCF × (1+g) / (WACC - g)
- Exit Multiple: EBITDA × Exit Multiple

**WACC (Weighted Average Cost of Capital):**
WACC = (E/V) × Re + (D/V) × Rd × (1-T)

Where:
- E = Equity value
- D = Debt value
- V = E + D (total value)
- Re = Cost of equity
- Rd = Cost of debt
- T = Tax rate

**Cost of Equity (CAPM):**
Re = Rf + β × (Rm - Rf)

Where:
- Rf = Risk-free rate
- β = Stock beta
- Rm - Rf = Market risk premium

**As Leverage Increases:**
- Cost of debt rises (higher default risk)
- Cost of equity rises (equity becomes riskier)
- Initially WACC decreases due to tax shield
- Eventually WACC increases as distress costs dominate""",
        applies_to=["technical"],
        job_roles=["ib_analyst", "finance", "pe", "equity_research"],
        key_points=[
            "DCF shows intrinsic value based on fundamentals",
            "Terminal value often dominates total value",
            "WACC represents blended cost of all capital",
            "Leverage has competing effects on WACC"
        ],
        examples=[],
        source="mergers-inquisitions",
        source_url="https://www.mergersandinquisitions.com/investment-banking-interview-questions-and-answers/"
    ),
]


# ==============================================================================
# DATA SCIENCE INTERVIEW KNOWLEDGE
# ==============================================================================

DATA_SCIENCE_KNOWLEDGE = [
    InterviewKnowledge(
        slug="data-science-interview-categories",
        title="Data Science Interview Question Categories",
        knowledge_type="structure",
        summary="Data science interviews test SQL (most important), Statistics, ML concepts, Python, and Case Studies.",
        content="""SQL is the most tested skill in data science interviews (90%+ frequency).

**SQL Questions (Critical)**
- Joins (INNER, LEFT, RIGHT, FULL)
- Window functions (RANK, ROW_NUMBER, LAG, LEAD)
- Aggregations and GROUP BY
- Subqueries and CTEs
- Performance optimization

**Statistics & A/B Testing**
- P-values and significance
- Type I/II errors
- Sample size calculation
- Experimental design
- Confidence intervals

**Machine Learning**
- Bias-variance tradeoff
- Overfitting and regularization
- Model evaluation metrics (precision, recall, F1, AUC)
- Feature engineering
- Common algorithms (Linear/Logistic Regression, Trees, Ensemble methods)

**Python/Coding**
- Pandas operations
- NumPy array manipulation
- Data cleaning and preprocessing
- Basic algorithms

**Case Studies**
- Designing metrics for features
- A/B test analysis
- Diagnosing metric changes
- Product analytics

**Interview Tip**: 80%+ of DS interviews require SQL proficiency. Master it first.""",
        applies_to=["technical", "candidate"],
        job_roles=["data_scientist", "data_analyst", "ml_engineer"],
        key_points=[
            "SQL is tested in 90%+ of interviews - prioritize it",
            "Know A/B testing inside and out",
            "Practice explaining ML concepts simply",
            "Case studies test business thinking, not just technical"
        ],
        examples=[
            "SQL: Write query for average order value by customer segment",
            "Stats: Design A/B test for new feature with proper sample size"
        ],
        source="interviewquery",
        source_url="https://www.interviewquery.com/p/data-science-interview-questions"
    ),

    InterviewKnowledge(
        slug="ab-testing-fundamentals",
        title="A/B Testing: Statistical Fundamentals",
        knowledge_type="technique",
        summary="Understanding p-values, significance, sample sizes, and common pitfalls in A/B testing.",
        content="""A/B testing is central to data science interviews.

**Key Concepts:**

**P-Value:**
"The probability of observing results as extreme as your observed results, assuming the null hypothesis is true."
- P < 0.05 typically considered significant
- NOT the probability that hypothesis is true

**Significance Level (α):**
- Threshold for rejecting null hypothesis
- Typically 0.05 (95% confidence)
- Lower α = fewer false positives, harder to detect real effects

**Statistical Power:**
- Probability of detecting a real effect
- Target: 80% or higher
- Higher sample size = higher power

**Type I Error (False Positive):**
- Concluding effect exists when it doesn't
- Controlled by significance level

**Type II Error (False Negative):**
- Missing a real effect
- Controlled by sample size and power

**Sample Size Calculation:**
Depends on:
- Baseline conversion rate
- Minimum detectable effect (MDE)
- Significance level
- Desired power

**Common Pitfalls:**
- Peeking at results (inflates false positives)
- Not accounting for multiple comparisons
- Insufficient sample size
- Ignoring novelty effects
- Wrong randomization unit""",
        applies_to=["technical"],
        job_roles=["data_scientist", "data_analyst", "product_analyst"],
        key_points=[
            "P-value is NOT probability hypothesis is true",
            "Always calculate required sample size before testing",
            "No peeking - determine sample size in advance",
            "Account for multiple comparisons (Bonferroni correction)"
        ],
        examples=[],
        source="interviewquery",
        source_url="https://www.interviewquery.com/p/data-science-interview-questions"
    ),
]


# ==============================================================================
# PRODUCT MANAGEMENT INTERVIEW KNOWLEDGE
# ==============================================================================

PM_KNOWLEDGE = [
    InterviewKnowledge(
        slug="pm-interview-question-types",
        title="Product Manager Interview: Five Question Types",
        knowledge_type="structure",
        summary="PM interviews test Behavioral, Product Sense/Design, Estimation, Strategy/Execution, and Technical knowledge.",
        content="""PM interviews are complex and multi-faceted.

**1. Behavioral Questions**
- "Tell me about a time you handled a difficult stakeholder"
- "Describe a product failure and what you learned"
- Use STAR method
- Show leadership and collaboration

**2. Product Sense/Design Questions (Most Common)**
- "How would you improve [product]?"
- "Design a [product] for [user segment]"
- Structure: Users → Pain Points → Solutions → Prioritize → Metrics
- 45-60 minute deep dives

**3. Estimation Questions**
- "How many Uber drivers are in San Francisco?"
- "Estimate YouTube's daily video views"
- Show structured thinking and reasonable assumptions
- Check reasonableness at the end

**4. Strategy/Execution Questions**
- "What goals would you set for Facebook Marketplace?"
- "How would you increase YouTube users?"
- Think: Growth levers, metrics, roadmap
- Consider trade-offs

**5. Technical Questions (for Technical PM roles)**
- "How would you explain machine learning to an executive?"
- "Walk me through a technical architecture"
- Know fundamentals, not deep expertise
- Focus on communication ability

**Key Frameworks:**
- CIRCLES (for product design)
- AARM (for prioritization)
- HEART metrics (for product success)""",
        applies_to=["candidate"],
        job_roles=["pm", "product_manager"],
        key_points=[
            "Product design questions are most important",
            "Always clarify the user and their needs first",
            "Prioritization should be explicit and justified",
            "End with measurable success metrics"
        ],
        examples=[
            "Design: 'Design a fitness app for Meta' - clarify user segment first",
            "Estimation: 'How many videos on YouTube daily' - break into components"
        ],
        source="product-school",
        source_url="https://productschool.com/blog/job-search/the-ultimate-list-product-manager-interview-questions"
    ),

    InterviewKnowledge(
        slug="pm-product-design-framework",
        title="Product Design Framework: Structured Approach",
        knowledge_type="framework",
        summary="A structured framework for answering 'Design a product for X' or 'How would you improve Y' questions.",
        content="""Use this framework for product sense/design questions.

**Step 1: Clarify & Ask Questions (2-3 min)**
- What's the goal? Revenue? Users? Engagement?
- Any constraints? Platform? Geography?
- What user segment should I focus on?

**Step 2: Define Users (3-5 min)**
- List 2-3 user segments
- Choose one to focus on (explain why)
- Describe their characteristics

**Step 3: Identify Pain Points (3-5 min)**
- What problems does this user face?
- What's their current journey?
- What are the biggest friction points?

**Step 4: Brainstorm Solutions (5-8 min)**
- Generate 3-5 potential solutions
- Think creatively but stay realistic
- Don't self-censor yet

**Step 5: Prioritize (5-8 min)**
- Evaluate: Impact, Effort, Risk
- Use a framework (RICE, ICE, etc.)
- Pick top 1-2 solutions
- Explain your reasoning

**Step 6: Define MVP (3-5 min)**
- What's the minimum viable version?
- Key features vs nice-to-haves
- How would you test/validate?

**Step 7: Success Metrics (2-3 min)**
- Primary metric (North Star)
- Secondary/guardrail metrics
- How would you measure success?

**Example Flow:**
Q: "How would you improve Spotify?"
A: Clarify goal (engagement), Focus on commuters, Pain point (podcast discovery), Solution (personalized commute mix), Metrics (listen time, completion rate)""",
        applies_to=["candidate"],
        job_roles=["pm", "product_manager"],
        key_points=[
            "Always clarify the goal before diving in",
            "Pick ONE user segment to focus on",
            "Prioritization is critical - show your reasoning",
            "End with measurable success metrics"
        ],
        examples=[],
        source="product-school",
        source_url="https://productschool.com/blog/job-search/the-ultimate-list-product-manager-interview-questions"
    ),
]


# ==============================================================================
# SALES/SDR INTERVIEW KNOWLEDGE
# ==============================================================================

SALES_SDR_KNOWLEDGE = [
    InterviewKnowledge(
        slug="sdr-interview-preparation",
        title="SDR Interview: Key Questions and Preparation",
        knowledge_type="preparation",
        summary="Sales Development Representative interviews test lead generation skills, objection handling, resilience, and CRM proficiency.",
        content="""SDR interviews assess sales skills and mental resilience.

**Common Interview Questions:**

**Experience & Skills:**
- "Describe your experience with lead generation"
- "What tools/CRM have you used?"
- "Can you share a successful cold outreach campaign?"
- "How do you prioritize leads?"

**Objection Handling:**
- "How do you handle objections during a sales call?"
- "Describe a time you turned a 'no' into a 'yes'"
- "What do you do when prospects say 'not interested'?"

**Resilience & Motivation:**
- "How do you handle rejection?" (Average SDR: 48 rejections per acceptance)
- "What keeps you motivated in sales?"
- "Tell me about your biggest sales failure"

**Role-Play Scenarios:**
- "Sell me this pen" - Ask qualifying questions first!
- Cold call role-play
- Objection handling simulation

**Key Statistics:**
- Candidates who asked qualifying questions first had 73% higher success
- Those who jumped into features failed 81% of the time
- Empathetic objection handlers closed 45% more deals

**What They're Looking For:**
- Persistence without aggression
- Ability to learn and adapt
- Strong communication skills
- Resilience to rejection
- Coachability""",
        applies_to=["candidate"],
        job_roles=["sdr", "sales", "bdr"],
        key_points=[
            "Always ask qualifying questions before pitching",
            "Prepare for objection handling role-plays",
            "Show resilience - they expect you to face rejection",
            "Research the company and their ICP"
        ],
        examples=[
            "'Sell me this pen': Ask 'What do you typically use pens for?' before describing features",
            "Objection 'No time': Schedule a callback rather than pushing"
        ],
        source="emailanalytics",
        source_url="https://emailanalytics.com/sales-interview-questions/"
    ),

    InterviewKnowledge(
        slug="cold-calling-objection-handling",
        title="Cold Calling Objection Handling Techniques",
        knowledge_type="technique",
        summary="Master techniques for handling common cold call objections: no time, not interested, using competitor.",
        content="""Objections are the start of conversation, not the end.

**Mindset Shift:**
"Objections are not rejections. There's a difference between 'never call again' and 'I can't talk now.'"

**Common Objections & Responses:**

**"I don't have time"**
Response: "I don't want you to be late. When can I call you back? Will tomorrow at the same time work?"
- Acknowledge their constraint
- Schedule specific follow-up
- Be persistent but respectful

**"We already use [competitor]"**
Response: "That's actually why I'm reaching out. We work with customers of [competitor] all the time. This is more about aligning on your priorities going forward."
- Don't attack the competitor
- Position as complementary
- Focus on their future needs

**"Not interested"**
Response: "I understand. Just curious - what would make a solution like this valuable for you?"
- Ask to understand the real objection
- Could be timing, budget, or authority

**"Send me an email"**
Response: "Happy to. What specifically would be most helpful to cover?"
- Get them to engage
- Make the email targeted

**Key Principles:**
- Listen to tone first, match energy
- Only ~10% of prospects are ready to buy now
- Track rejections and learn patterns
- Successful SDRs speak only ~45% of the time
- Asking 11-14 questions correlates with 70% higher success""",
        applies_to=["candidate", "technique"],
        job_roles=["sdr", "sales", "bdr"],
        key_points=[
            "Objections often mask the real concern",
            "Ask questions, don't argue",
            "Schedule specific follow-ups",
            "Listen more than you talk (45% talk time)"
        ],
        examples=[],
        source="cognism",
        source_url="https://www.cognism.com/blog/cold-call-objections"
    ),
]


# ==============================================================================
# TEACHER INTERVIEW KNOWLEDGE
# ==============================================================================

TEACHER_KNOWLEDGE = [
    InterviewKnowledge(
        slug="teacher-interview-preparation",
        title="Teacher Interview: Key Questions and Preparation",
        knowledge_type="preparation",
        summary="Teacher interviews assess classroom management, teaching philosophy, student engagement, and curriculum knowledge.",
        content="""Teacher interviews evaluate both pedagogy and practical skills.

**Common Question Categories:**

**Teaching Philosophy:**
- "What is your teaching philosophy?"
- "How does your philosophy come to life in your classroom?"
- Connect philosophy to concrete practices

**Classroom Management:**
- "What is your classroom management style?"
- "How do you handle disruptive students?"
- Show proactive approach, not just reactive

**Differentiation & Engagement:**
- "How do you differentiate instruction?"
- "How do you engage reluctant learners?"
- Show awareness of diverse learning needs

**Assessment & Feedback:**
- "How do you assess student learning?"
- "How do you provide feedback?"
- Mix of formative and summative assessment

**Parent Communication:**
- "How do you handle difficult parents?"
- "How do you keep parents informed?"

**Response Framework:**
1. Understand the question (what are they really asking?)
2. State your philosophy/approach
3. Describe specific strategies
4. Explain benefits/outcomes
5. Provide concrete example

**Sample Answer Structure for Management:**
"I believe in proactive classroom management built on clear expectations, positive relationships, and consistent routines. Specifically, I establish procedures for everything during the first two weeks, practice until automatic, and prioritize building rapport with students...."

**Interview Tips:**
- Research the school's mission and values
- Prepare examples using STAR method
- Have questions ready about the school
- Be prepared for demo lesson if requested""",
        applies_to=["candidate"],
        job_roles=["teacher", "educator"],
        key_points=[
            "Link philosophy to concrete practices",
            "Show proactive classroom management",
            "Demonstrate differentiation awareness",
            "Research the specific school and district"
        ],
        examples=[
            "Philosophy: 'I believe every student can learn with the right support and environment'",
            "Management: 'Clear expectations + consistent routines + positive relationships'"
        ],
        source="web-research",
        source_url="https://www.tealhq.com/interview-questions/teacher"
    ),
]


# ==============================================================================
# SAMPLE INTERVIEW QUESTIONS BY DOMAIN
# ==============================================================================

SAMPLE_QUESTIONS = [
    # Behavioral Questions
    InterviewQuestion(
        question_text="Tell me about a time you had to influence someone who initially disagreed with you.",
        question_type="behavioral",
        difficulty=3,
        tags=["influence", "persuasion", "communication", "conflict_resolution"],
        context="Tests ability to influence without authority and navigate disagreement professionally.",
        follow_up_questions=[
            "What was their initial objection?",
            "How did you adapt your approach?",
            "What would you do differently?"
        ],
        source="awesome-behavioral-interviews"
    ),
    InterviewQuestion(
        question_text="Describe a situation where you made a mistake at work. How did you handle it?",
        question_type="behavioral",
        difficulty=3,
        tags=["accountability", "growth", "problem_solving", "integrity"],
        context="Tests accountability, learning orientation, and how candidate handles failure.",
        follow_up_questions=[
            "What did you learn from this experience?",
            "How did you prevent similar mistakes?",
            "How did your team/manager respond?"
        ],
        source="awesome-behavioral-interviews"
    ),

    # System Design Questions
    InterviewQuestion(
        question_text="Design a URL shortening service like bit.ly",
        question_type="technical",
        difficulty=4,
        tags=["system_design", "distributed_systems", "databases", "scalability"],
        context="Classic system design question testing understanding of hashing, databases, and scale.",
        follow_up_questions=[
            "How would you handle hash collisions?",
            "How would you implement analytics?",
            "How would you scale to 1 billion URLs?"
        ],
        source="system-design-primer"
    ),
    InterviewQuestion(
        question_text="Design a rate limiter for an API",
        question_type="technical",
        difficulty=4,
        tags=["system_design", "algorithms", "distributed_systems"],
        context="Tests understanding of algorithms (token bucket, sliding window) and distributed systems.",
        follow_up_questions=[
            "What algorithm would you use?",
            "How would you handle distributed rate limiting?",
            "How would you handle different rate limits per user tier?"
        ],
        source="system-design-primer"
    ),

    # PM Questions
    InterviewQuestion(
        question_text="How would you improve Instagram Stories?",
        question_type="situational",
        difficulty=3,
        tags=["product_sense", "product_design", "user_experience", "social_media"],
        context="Product design question testing user empathy, prioritization, and metrics thinking.",
        follow_up_questions=[
            "Who is the target user for this improvement?",
            "How would you measure success?",
            "What are the potential risks?"
        ],
        source="product-school"
    ),
    InterviewQuestion(
        question_text="Estimate the number of Uber drivers in San Francisco",
        question_type="technical",
        difficulty=3,
        tags=["estimation", "market_sizing", "analytical"],
        context="Tests structured thinking and ability to make reasonable assumptions.",
        follow_up_questions=[
            "Walk me through your assumptions",
            "How would you validate this estimate?",
            "What factors might cause this to change?"
        ],
        source="product-school"
    ),

    # Finance Questions
    InterviewQuestion(
        question_text="Walk me through a DCF analysis",
        question_type="technical",
        difficulty=4,
        tags=["finance", "valuation", "dcf", "investment_banking"],
        context="Fundamental IB technical question testing valuation methodology understanding.",
        follow_up_questions=[
            "What discount rate would you use?",
            "How do you calculate terminal value?",
            "When would you NOT use a DCF?"
        ],
        source="mergers-inquisitions"
    ),
    InterviewQuestion(
        question_text="Why do you want to work in investment banking?",
        question_type="general",
        difficulty=2,
        tags=["motivation", "fit", "investment_banking", "career"],
        context="Critical fit question - must show genuine interest and specific reasoning.",
        follow_up_questions=[
            "Why this firm specifically?",
            "What other careers have you considered?",
            "Where do you see yourself in 5 years?"
        ],
        source="mergers-inquisitions"
    ),

    # Data Science Questions
    InterviewQuestion(
        question_text="Explain the difference between L1 and L2 regularization",
        question_type="technical",
        difficulty=3,
        tags=["machine_learning", "regularization", "data_science", "statistics"],
        context="Tests understanding of regularization techniques and when to use each.",
        follow_up_questions=[
            "When would you use L1 vs L2?",
            "What is elastic net?",
            "How does regularization prevent overfitting?"
        ],
        source="data-science-interviews"
    ),
    InterviewQuestion(
        question_text="Design an A/B test to measure the impact of a new feature",
        question_type="situational",
        difficulty=4,
        tags=["ab_testing", "statistics", "experimentation", "data_science"],
        context="Tests experimental design, metrics selection, and statistical understanding.",
        follow_up_questions=[
            "How would you calculate sample size?",
            "What metrics would you track?",
            "How would you handle multiple comparisons?"
        ],
        source="interviewquery"
    ),

    # Sales/SDR Questions
    InterviewQuestion(
        question_text="A prospect says 'We're happy with our current solution.' How do you respond?",
        question_type="situational",
        difficulty=3,
        tags=["sales", "objection_handling", "sdr", "cold_calling"],
        context="Tests objection handling skills and ability to continue conversation.",
        follow_up_questions=[
            "What questions would you ask?",
            "How do you handle 'not interested'?",
            "When do you know to move on?"
        ],
        source="cognism"
    ),

    # Case Interview Questions
    InterviewQuestion(
        question_text="Our client is a retail chain experiencing declining profitability. How would you approach this?",
        question_type="situational",
        difficulty=4,
        tags=["case_interview", "consulting", "profitability", "strategy"],
        context="Classic profitability case testing structured thinking and business acumen.",
        follow_up_questions=[
            "What would you look at first?",
            "How would you structure your analysis?",
            "What additional information would you need?"
        ],
        source="preplounge"
    ),

    # Teacher Questions
    InterviewQuestion(
        question_text="A student is consistently disruptive in class. How do you handle this?",
        question_type="situational",
        difficulty=3,
        tags=["classroom_management", "teaching", "discipline", "education"],
        context="Tests classroom management approach and student-centered thinking.",
        follow_up_questions=[
            "How do you prevent disruptions proactively?",
            "When would you involve parents?",
            "How do you balance individual needs with class needs?"
        ],
        source="web-research"
    ),
]


# ==============================================================================
# DATABASE INSERTER
# ==============================================================================

class ExternalResourcesInserter:
    """Insert web-researched content into database"""

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None

    async def connect(self):
        """Create connection pool"""
        self.pool = await asyncpg.create_pool(self.database_url)
        print("[DB] Connected for external resources insertion")

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()

    async def insert_knowledge(self, knowledge: InterviewKnowledge) -> Optional[str]:
        """Insert knowledge article"""
        async with self.pool.acquire() as conn:
            try:
                await conn.execute("""
                    INSERT INTO interview_knowledge (
                        slug, title, knowledge_type, summary, content,
                        applies_to, job_roles, key_points, examples,
                        source, source_url
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    ON CONFLICT (slug) DO UPDATE SET
                        title = EXCLUDED.title,
                        summary = EXCLUDED.summary,
                        content = EXCLUDED.content,
                        key_points = EXCLUDED.key_points,
                        examples = EXCLUDED.examples,
                        updated_at = NOW()
                """,
                    knowledge.slug,
                    knowledge.title,
                    knowledge.knowledge_type,
                    knowledge.summary,
                    knowledge.content,
                    knowledge.applies_to,
                    knowledge.job_roles,
                    json.dumps(knowledge.key_points),
                    json.dumps(knowledge.examples),
                    knowledge.source,
                    knowledge.source_url
                )
                return knowledge.slug
            except Exception as e:
                print(f"  [ERROR] Failed to insert knowledge {knowledge.slug}: {e}")
                return None

    async def insert_question(self, question: InterviewQuestion) -> Optional[str]:
        """Insert interview question"""
        async with self.pool.acquire() as conn:
            # Check if question already exists (by fingerprint or text similarity)
            existing = await conn.fetchval("""
                SELECT id FROM questions
                WHERE question_text ILIKE $1
                LIMIT 1
            """, question.question_text[:50] + '%')

            if existing:
                print(f"  [SKIP] Question already exists: {question.question_text[:40]}...")
                return str(existing)

            try:
                question_id = await conn.fetchval("""
                    INSERT INTO questions (
                        question_text, question_type, difficulty, tags,
                        context, follow_up_questions, source
                    ) VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7)
                    RETURNING id
                """,
                    question.question_text,
                    question.question_type,
                    question.difficulty,
                    question.tags,
                    question.context,
                    json.dumps(question.follow_up_questions),
                    question.source
                )
                return str(question_id)
            except Exception as e:
                print(f"  [ERROR] Failed to insert question: {e}")
                return None

    async def get_stats(self) -> dict:
        """Get database statistics"""
        async with self.pool.acquire() as conn:
            knowledge_count = await conn.fetchval(
                "SELECT COUNT(*) FROM interview_knowledge WHERE source = 'web-research' OR source LIKE '%github%' OR source LIKE '%primer%' OR source LIKE '%preplounge%' OR source LIKE '%inquisitions%'"
            )
            questions_count = await conn.fetchval(
                "SELECT COUNT(*) FROM questions WHERE source LIKE '%research%' OR source LIKE '%primer%' OR source LIKE '%school%' OR source LIKE '%cognism%'"
            )

        return {
            'external_knowledge': knowledge_count,
            'external_questions': questions_count
        }


# ==============================================================================
# MAIN LOADER
# ==============================================================================

async def load_external_resources():
    """Main entry point to load external web-researched content"""

    print("\n" + "#" * 60)
    print("#  EXTERNAL RESOURCES LOADER")
    print("#  Loading web-researched interview content")
    print("#" * 60)

    inserter = ExternalResourcesInserter()
    await inserter.connect()

    all_knowledge = (
        SYSTEM_DESIGN_KNOWLEDGE +
        BEHAVIORAL_KNOWLEDGE +
        CASE_INTERVIEW_KNOWLEDGE +
        FINANCE_KNOWLEDGE +
        DATA_SCIENCE_KNOWLEDGE +
        PM_KNOWLEDGE +
        SALES_SDR_KNOWLEDGE +
        TEACHER_KNOWLEDGE
    )

    # Insert knowledge articles
    print("\n" + "=" * 60)
    print("INSERTING KNOWLEDGE ARTICLES")
    print("=" * 60)

    success_count = 0
    for knowledge in all_knowledge:
        result = await inserter.insert_knowledge(knowledge)
        if result:
            print(f"  [OK] {knowledge.title[:50]}...")
            success_count += 1
        else:
            print(f"  [FAIL] {knowledge.title[:50]}...")

    print(f"\nKnowledge articles inserted: {success_count}/{len(all_knowledge)}")

    # Insert sample questions
    print("\n" + "=" * 60)
    print("INSERTING SAMPLE QUESTIONS")
    print("=" * 60)

    question_count = 0
    for question in SAMPLE_QUESTIONS:
        result = await inserter.insert_question(question)
        if result:
            print(f"  [OK] {question.question_text[:50]}...")
            question_count += 1

    print(f"\nQuestions inserted/found: {question_count}/{len(SAMPLE_QUESTIONS)}")

    # Get final stats
    stats = await inserter.get_stats()

    print("\n" + "=" * 60)
    print("DATABASE TOTALS")
    print("=" * 60)
    print(f"  External knowledge articles: {stats['external_knowledge']}")
    print(f"  External questions: {stats['external_questions']}")

    await inserter.close()

    return stats


if __name__ == "__main__":
    asyncio.run(load_external_resources())
