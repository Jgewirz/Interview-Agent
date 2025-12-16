"""
Behavioral Interview Dataset Loader
STAR method questions organized by competency
"""

from dataclasses import dataclass, field
from typing import Optional
import asyncio


@dataclass
class BehavioralQuestion:
    """Behavioral interview question with STAR guidance"""
    question_text: str
    competency: str  # leadership, teamwork, problem-solving, etc.
    star_guidance: Optional[dict] = None  # {situation, task, action, result}
    follow_ups: list[str] = field(default_factory=list)
    good_signals: list[str] = field(default_factory=list)
    red_flags: list[str] = field(default_factory=list)
    difficulty: int = 3
    job_roles: list[str] = field(default_factory=list)  # applicable roles
    source: str = ''


class BehavioralInterviewLoader:
    """
    Loads behavioral interview questions organized by competency
    with STAR method guidance for evaluation
    """

    # Comprehensive behavioral questions by competency
    BEHAVIORAL_QUESTIONS = {
        'leadership': [
            {
                'question': 'Tell me about a time you led a team through a difficult situation.',
                'star_guidance': {
                    'situation': 'Describe the challenge, team size, and stakes',
                    'task': 'What was your specific responsibility as the leader?',
                    'action': 'What leadership actions did you take? How did you motivate the team?',
                    'result': 'Quantify outcomes: project success, team morale, lessons learned'
                },
                'follow_ups': [
                    'How did you handle team members who were resistant?',
                    'What would you do differently?',
                    'How did you communicate with stakeholders during this?'
                ],
                'good_signals': [
                    'Takes ownership of both successes and failures',
                    'Shows empathy and emotional intelligence',
                    'Provides specific examples of influence tactics',
                    'Demonstrates adaptability in leadership style'
                ],
                'red_flags': [
                    'Takes all credit, blames others for failures',
                    'Cannot provide specific details',
                    'Shows authoritarian approach without flexibility',
                    'No mention of team development or growth'
                ],
                'difficulty': 4,
                'job_roles': ['manager', 'senior', 'staff', 'director']
            },
            {
                'question': 'Describe a time when you had to make an unpopular decision.',
                'star_guidance': {
                    'situation': 'What was the context and why was the decision unpopular?',
                    'task': 'What was at stake if no decision was made?',
                    'action': 'How did you communicate and implement the decision?',
                    'result': 'What was the outcome? How did you manage the fallout?'
                },
                'follow_ups': [
                    'How did you build consensus afterward?',
                    'What feedback did you receive?',
                    'Would you make the same decision again?'
                ],
                'good_signals': [
                    'Shows courage and conviction',
                    'Balances decisiveness with empathy',
                    'Communicates rationale clearly',
                    'Takes responsibility for outcomes'
                ],
                'red_flags': [
                    'Avoids taking responsibility',
                    'Cannot articulate decision rationale',
                    'Shows no awareness of impact on others'
                ],
                'difficulty': 4,
                'job_roles': ['manager', 'senior', 'staff', 'director']
            },
            {
                'question': 'Tell me about a time you mentored someone and helped them grow.',
                'star_guidance': {
                    'situation': 'Who were you mentoring and what was their starting point?',
                    'task': 'What development goals did you set together?',
                    'action': 'What specific coaching techniques did you use?',
                    'result': 'How did the person grow? What was the measurable impact?'
                },
                'follow_ups': [
                    'How did you tailor your approach to their learning style?',
                    'What was the most challenging aspect of mentoring them?',
                    'How do you balance mentoring with your other responsibilities?'
                ],
                'good_signals': [
                    'Shows genuine investment in others\' growth',
                    'Adapts coaching style to individual needs',
                    'Provides specific developmental examples',
                    'Celebrates mentee achievements'
                ],
                'red_flags': [
                    'Focuses only on teaching, not learning',
                    'Cannot provide specific examples',
                    'Takes credit for mentee\'s success'
                ],
                'difficulty': 3,
                'job_roles': ['senior', 'staff', 'manager', 'director']
            },
            {
                'question': 'Describe a situation where you had to influence without direct authority.',
                'star_guidance': {
                    'situation': 'What was the goal and who needed to be influenced?',
                    'task': 'Why didn\'t you have direct authority?',
                    'action': 'What influence tactics did you use?',
                    'result': 'Did you achieve your goal? What did you learn?'
                },
                'follow_ups': [
                    'How did you build trust with those stakeholders?',
                    'What resistance did you encounter?',
                    'How long did it take to achieve alignment?'
                ],
                'good_signals': [
                    'Uses data and logic to persuade',
                    'Builds coalitions effectively',
                    'Shows patience and persistence',
                    'Adapts approach based on stakeholder'
                ],
                'red_flags': [
                    'Relies on escalation rather than influence',
                    'Shows frustration with process',
                    'Cannot articulate influence strategy'
                ],
                'difficulty': 4,
                'job_roles': ['mid', 'senior', 'staff', 'pm']
            },
        ],

        'problem_solving': [
            {
                'question': 'Tell me about the most complex problem you\'ve solved at work.',
                'star_guidance': {
                    'situation': 'What made the problem complex? What were the constraints?',
                    'task': 'What was your specific role in solving it?',
                    'action': 'Walk me through your problem-solving approach',
                    'result': 'What was the outcome? What did you learn?'
                },
                'follow_ups': [
                    'What alternatives did you consider?',
                    'How did you validate your solution?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Breaks down complex problems systematically',
                    'Considers multiple approaches',
                    'Uses data to inform decisions',
                    'Iterates based on feedback'
                ],
                'red_flags': [
                    'Jumps to solutions without analysis',
                    'Cannot explain reasoning',
                    'No consideration of alternatives'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
            {
                'question': 'Describe a time when you had to make a decision with incomplete information.',
                'star_guidance': {
                    'situation': 'What information was missing and why?',
                    'task': 'What was the time pressure?',
                    'action': 'How did you proceed? What frameworks did you use?',
                    'result': 'What was the outcome? How did you manage risk?'
                },
                'follow_ups': [
                    'How did you communicate uncertainty to stakeholders?',
                    'What would have helped you make a better decision?',
                    'How do you balance analysis paralysis vs. rushing?'
                ],
                'good_signals': [
                    'Comfortable with ambiguity',
                    'Uses frameworks to structure thinking',
                    'Seeks additional input efficiently',
                    'Documents assumptions'
                ],
                'red_flags': [
                    'Paralyzed by uncertainty',
                    'Makes reckless decisions',
                    'Cannot articulate decision framework'
                ],
                'difficulty': 4,
                'job_roles': ['mid', 'senior', 'staff', 'pm', 'manager']
            },
            {
                'question': 'Tell me about a time you identified a problem before it became critical.',
                'star_guidance': {
                    'situation': 'What signals indicated there was a problem?',
                    'task': 'Why was early detection important?',
                    'action': 'How did you investigate and escalate?',
                    'result': 'What was prevented? How did you implement safeguards?'
                },
                'follow_ups': [
                    'What monitoring did you put in place afterward?',
                    'How did you convince others it was a real issue?',
                    'What would have happened if you hadn\'t caught it?'
                ],
                'good_signals': [
                    'Proactive monitoring mindset',
                    'Pattern recognition skills',
                    'Takes initiative without being asked',
                    'Quantifies risk and impact'
                ],
                'red_flags': [
                    'Only reactive problem-solving',
                    'Cannot explain how they identified the issue',
                    'Waited too long to escalate'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'staff', 'devops']
            },
            {
                'question': 'Describe a time you had to debug a difficult production issue.',
                'star_guidance': {
                    'situation': 'What was the issue and its impact?',
                    'task': 'What was your role in the debugging effort?',
                    'action': 'Walk me through your debugging process',
                    'result': 'How quickly was it resolved? What prevention was implemented?'
                },
                'follow_ups': [
                    'How did you communicate status during the incident?',
                    'What tools did you use?',
                    'What was the root cause?'
                ],
                'good_signals': [
                    'Systematic debugging approach',
                    'Stays calm under pressure',
                    'Documents and shares findings',
                    'Implements preventive measures'
                ],
                'red_flags': [
                    'Panics under pressure',
                    'Random trial-and-error approach',
                    'No post-mortem or learning'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'devops']
            },
        ],

        'teamwork': [
            {
                'question': 'Tell me about a time you worked with a difficult colleague.',
                'star_guidance': {
                    'situation': 'What made the colleague difficult? What was at stake?',
                    'task': 'What did you need to accomplish together?',
                    'action': 'How did you approach the relationship?',
                    'result': 'Did the working relationship improve? What was the project outcome?'
                },
                'follow_ups': [
                    'Did you involve your manager?',
                    'What did you learn about yourself?',
                    'How do you prevent similar situations?'
                ],
                'good_signals': [
                    'Shows empathy and seeks to understand',
                    'Focuses on shared goals',
                    'Adapts communication style',
                    'Maintains professionalism'
                ],
                'red_flags': [
                    'Blames the other person entirely',
                    'Escalates immediately without trying to resolve',
                    'Shows no self-reflection'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
            {
                'question': 'Describe a successful collaboration across teams or departments.',
                'star_guidance': {
                    'situation': 'What teams were involved? What was the project?',
                    'task': 'What was your role in facilitating collaboration?',
                    'action': 'How did you align different priorities and work styles?',
                    'result': 'What was the outcome? What made it successful?'
                },
                'follow_ups': [
                    'What challenges did you face in coordination?',
                    'How did you handle conflicting priorities?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Builds relationships across boundaries',
                    'Clarifies roles and responsibilities',
                    'Facilitates effective communication',
                    'Celebrates collective success'
                ],
                'red_flags': [
                    'Works in isolation',
                    'Creates adversarial dynamics',
                    'Cannot navigate different team cultures'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'staff', 'pm']
            },
            {
                'question': 'Tell me about a time you disagreed with your team\'s direction.',
                'star_guidance': {
                    'situation': 'What was the disagreement about?',
                    'task': 'What was your perspective and why?',
                    'action': 'How did you voice your disagreement? How was it resolved?',
                    'result': 'What was the final decision? How did you support it?'
                },
                'follow_ups': [
                    'Did you commit to the decision even if you disagreed?',
                    'How did you voice dissent constructively?',
                    'Were you ultimately right or wrong?'
                ],
                'good_signals': [
                    'Disagrees respectfully with data',
                    'Commits after decision is made',
                    'Learns from being wrong',
                    'Maintains relationships despite disagreement'
                ],
                'red_flags': [
                    'Cannot commit after disagreeing',
                    'Undermines decisions they opposed',
                    'Avoids conflict entirely'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
            {
                'question': 'Describe how you\'ve contributed to improving team culture or processes.',
                'star_guidance': {
                    'situation': 'What aspect of culture or process needed improvement?',
                    'task': 'What drove you to take action?',
                    'action': 'What specific initiatives did you lead or contribute to?',
                    'result': 'What measurable improvements occurred?'
                },
                'follow_ups': [
                    'How did you get buy-in from the team?',
                    'What resistance did you encounter?',
                    'How do you sustain improvements?'
                ],
                'good_signals': [
                    'Takes initiative on culture',
                    'Leads by example',
                    'Measures impact of changes',
                    'Sustains improvements over time'
                ],
                'red_flags': [
                    'Complains but doesn\'t act',
                    'Cannot point to specific contributions',
                    'Expects others to change without self-change'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'staff', 'manager']
            },
        ],

        'communication': [
            {
                'question': 'Tell me about a time you had to explain a complex technical concept to a non-technical audience.',
                'star_guidance': {
                    'situation': 'What was the concept and who was the audience?',
                    'task': 'Why was it important they understand?',
                    'action': 'How did you simplify without losing accuracy?',
                    'result': 'Did they understand? How did you verify?'
                },
                'follow_ups': [
                    'What analogies or visuals did you use?',
                    'How did you check for understanding?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Adapts language to audience',
                    'Uses analogies effectively',
                    'Checks for understanding',
                    'Patient with questions'
                ],
                'red_flags': [
                    'Uses jargon without awareness',
                    'Gets frustrated with questions',
                    'Cannot simplify concepts'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'staff', 'pm']
            },
            {
                'question': 'Describe a time you had to deliver bad news to a stakeholder.',
                'star_guidance': {
                    'situation': 'What was the bad news and who needed to know?',
                    'task': 'What was at stake in how you delivered it?',
                    'action': 'How did you prepare and deliver the message?',
                    'result': 'How was it received? What was the outcome?'
                },
                'follow_ups': [
                    'How did you manage their emotional reaction?',
                    'Did you propose solutions alongside the problem?',
                    'What did you learn about delivering difficult messages?'
                ],
                'good_signals': [
                    'Delivers news directly and early',
                    'Provides context and solutions',
                    'Shows empathy while being honest',
                    'Follows up appropriately'
                ],
                'red_flags': [
                    'Delays or avoids bad news',
                    'Blames others',
                    'No proposed solutions',
                    'Insensitive to impact'
                ],
                'difficulty': 4,
                'job_roles': ['mid', 'senior', 'staff', 'pm', 'manager']
            },
            {
                'question': 'Tell me about a miscommunication that caused problems. How did you resolve it?',
                'star_guidance': {
                    'situation': 'What was miscommunicated and between whom?',
                    'task': 'What problems did it cause?',
                    'action': 'How did you identify and resolve the miscommunication?',
                    'result': 'What was the outcome? What safeguards did you put in place?'
                },
                'follow_ups': [
                    'What was your role in the miscommunication?',
                    'How do you prevent similar issues?',
                    'How has this changed your communication style?'
                ],
                'good_signals': [
                    'Takes responsibility for own role',
                    'Acts quickly to clarify',
                    'Implements prevention measures',
                    'Shows self-awareness'
                ],
                'red_flags': [
                    'Blames others entirely',
                    'Doesn\'t learn from mistakes',
                    'Defensive about own communication'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
        ],

        'adaptability': [
            {
                'question': 'Tell me about a time you had to quickly learn a new technology or skill.',
                'star_guidance': {
                    'situation': 'What did you need to learn and why?',
                    'task': 'What was the timeline and pressure?',
                    'action': 'How did you approach learning it quickly?',
                    'result': 'How effectively did you apply the new skill?'
                },
                'follow_ups': [
                    'What resources did you use?',
                    'How do you stay current with new technologies?',
                    'What was the hardest part of learning?'
                ],
                'good_signals': [
                    'Proactive learning approach',
                    'Multiple learning strategies',
                    'Applies learning quickly',
                    'Shares knowledge with team'
                ],
                'red_flags': [
                    'Resistant to learning new things',
                    'Depends entirely on formal training',
                    'Cannot learn under pressure'
                ],
                'difficulty': 2,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
            {
                'question': 'Describe a time when requirements changed significantly mid-project.',
                'star_guidance': {
                    'situation': 'What changed and why?',
                    'task': 'What was the impact on your work?',
                    'action': 'How did you adapt your approach?',
                    'result': 'What was the outcome despite the changes?'
                },
                'follow_ups': [
                    'How did you manage stakeholder expectations?',
                    'What could have been done to prevent the changes?',
                    'How did you prioritize what to keep vs. cut?'
                ],
                'good_signals': [
                    'Flexible and solution-oriented',
                    'Communicates impact clearly',
                    'Reprioritizes effectively',
                    'Maintains positive attitude'
                ],
                'red_flags': [
                    'Rigid and resistant to change',
                    'Complains without proposing solutions',
                    'Cannot reprioritize'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff', 'pm']
            },
            {
                'question': 'Tell me about a failure you experienced. What did you learn?',
                'star_guidance': {
                    'situation': 'What was the failure and its context?',
                    'task': 'What were you trying to achieve?',
                    'action': 'What led to the failure? How did you respond?',
                    'result': 'What did you learn? How have you applied it?'
                },
                'follow_ups': [
                    'How did you communicate the failure?',
                    'What would you do differently?',
                    'How has this changed your approach?'
                ],
                'good_signals': [
                    'Takes ownership of failure',
                    'Demonstrates learning and growth',
                    'Shows resilience',
                    'Has applied lessons learned'
                ],
                'red_flags': [
                    'Cannot recall any failures',
                    'Blames others',
                    'No lessons learned',
                    'Still defensive about it'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff', 'manager']
            },
        ],

        'customer_focus': [
            {
                'question': 'Tell me about a time you went above and beyond for a customer or user.',
                'star_guidance': {
                    'situation': 'What was the customer\'s situation or need?',
                    'task': 'What was expected vs. what you decided to do?',
                    'action': 'How did you go above and beyond?',
                    'result': 'What was the customer impact? Business impact?'
                },
                'follow_ups': [
                    'How do you balance customer satisfaction with business constraints?',
                    'How did your manager react?',
                    'Would you do it again?'
                ],
                'good_signals': [
                    'Customer-centric mindset',
                    'Takes initiative',
                    'Balances customer and business needs',
                    'Creates lasting relationships'
                ],
                'red_flags': [
                    'Customer is afterthought',
                    'Only does minimum required',
                    'Cannot empathize with users'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'csm', 'pm']
            },
            {
                'question': 'Describe a time you had to push back on a customer request.',
                'star_guidance': {
                    'situation': 'What did the customer want and why couldn\'t you deliver it?',
                    'task': 'How did you balance customer satisfaction with constraints?',
                    'action': 'How did you communicate the pushback?',
                    'result': 'How did the customer respond? What alternatives did you offer?'
                },
                'follow_ups': [
                    'How did you maintain the relationship?',
                    'Did you offer alternatives?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Honest about limitations',
                    'Offers alternatives',
                    'Maintains relationship',
                    'Explains reasoning clearly'
                ],
                'red_flags': [
                    'Always says yes then under-delivers',
                    'Blames internal teams to customer',
                    'No alternatives offered'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'csm', 'ae', 'pm']
            },
        ],

        'ownership': [
            {
                'question': 'Tell me about a project you owned from start to finish.',
                'star_guidance': {
                    'situation': 'What was the project and its scope?',
                    'task': 'What did ownership mean in this context?',
                    'action': 'How did you drive it forward? What obstacles did you overcome?',
                    'result': 'What was the outcome? What would you do differently?'
                },
                'follow_ups': [
                    'How did you handle dependencies on other teams?',
                    'What was the hardest part of owning it end-to-end?',
                    'How did you measure success?'
                ],
                'good_signals': [
                    'Takes full responsibility',
                    'Drives through obstacles',
                    'Seeks feedback and iterates',
                    'Celebrates team contributions'
                ],
                'red_flags': [
                    'Waits to be told what to do',
                    'Gives up at first obstacle',
                    'Cannot work independently'
                ],
                'difficulty': 3,
                'job_roles': ['mid', 'senior', 'staff']
            },
            {
                'question': 'Describe a time you took initiative on something outside your normal responsibilities.',
                'star_guidance': {
                    'situation': 'What opportunity did you identify?',
                    'task': 'Why did you decide to take it on?',
                    'action': 'How did you balance it with your regular work?',
                    'result': 'What was the impact? How was it received?'
                },
                'follow_ups': [
                    'Did you get permission first?',
                    'How did your manager react?',
                    'What did you learn?'
                ],
                'good_signals': [
                    'Proactive problem identification',
                    'Takes calculated risks',
                    'Manages time effectively',
                    'Creates value beyond job description'
                ],
                'red_flags': [
                    'Only does assigned work',
                    'Waits to be asked',
                    'Cannot identify opportunities'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
        ],

        'time_management': [
            {
                'question': 'Tell me about a time you had to manage multiple competing priorities.',
                'star_guidance': {
                    'situation': 'What were the competing priorities?',
                    'task': 'What constraints did you face (time, resources)?',
                    'action': 'How did you prioritize and manage your time?',
                    'result': 'What was the outcome for each priority?'
                },
                'follow_ups': [
                    'How did you decide what to deprioritize?',
                    'How did you communicate trade-offs?',
                    'What tools or frameworks do you use?'
                ],
                'good_signals': [
                    'Clear prioritization framework',
                    'Communicates trade-offs',
                    'Delivers on commitments',
                    'Seeks help when needed'
                ],
                'red_flags': [
                    'Cannot prioritize',
                    'Over-commits',
                    'Misses deadlines frequently'
                ],
                'difficulty': 2,
                'job_roles': ['junior', 'mid', 'senior', 'staff', 'pm']
            },
            {
                'question': 'Describe a time you had to meet a tight deadline.',
                'star_guidance': {
                    'situation': 'What was the deadline and why was it tight?',
                    'task': 'What was the scope of work?',
                    'action': 'How did you manage to meet the deadline?',
                    'result': 'Did you meet it? What was the quality of the work?'
                },
                'follow_ups': [
                    'What did you sacrifice to meet the deadline?',
                    'How did you manage stress?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Plans and executes efficiently',
                    'Communicates risks early',
                    'Makes smart trade-offs',
                    'Maintains quality under pressure'
                ],
                'red_flags': [
                    'Cuts corners without disclosure',
                    'Burns out self or team',
                    'Consistently misses deadlines'
                ],
                'difficulty': 2,
                'job_roles': ['junior', 'mid', 'senior', 'staff']
            },
        ],

        'conflict_resolution': [
            {
                'question': 'Tell me about a conflict you had with a coworker. How did you resolve it?',
                'star_guidance': {
                    'situation': 'What was the conflict about?',
                    'task': 'What was at stake if unresolved?',
                    'action': 'What steps did you take to resolve it?',
                    'result': 'What was the outcome? How is the relationship now?'
                },
                'follow_ups': [
                    'Did you involve your manager?',
                    'What would you do differently?',
                    'What did you learn about conflict resolution?'
                ],
                'good_signals': [
                    'Addresses conflict directly but respectfully',
                    'Seeks to understand other perspective',
                    'Finds win-win solutions',
                    'Maintains relationships'
                ],
                'red_flags': [
                    'Avoids conflict entirely',
                    'Escalates immediately',
                    'Holds grudges',
                    'Cannot see other perspectives'
                ],
                'difficulty': 3,
                'job_roles': ['junior', 'mid', 'senior', 'staff', 'manager']
            },
            {
                'question': 'Describe a time you mediated a conflict between team members.',
                'star_guidance': {
                    'situation': 'What was the conflict and between whom?',
                    'task': 'Why did you get involved?',
                    'action': 'How did you facilitate resolution?',
                    'result': 'What was the outcome? What did you learn?'
                },
                'follow_ups': [
                    'Did you remain neutral?',
                    'How did you ensure both parties felt heard?',
                    'What would you do differently?'
                ],
                'good_signals': [
                    'Neutral and fair',
                    'Good listening skills',
                    'Focuses on issues not personalities',
                    'Achieves lasting resolution'
                ],
                'red_flags': [
                    'Takes sides',
                    'Imposes solutions',
                    'Avoids difficult conversations'
                ],
                'difficulty': 4,
                'job_roles': ['senior', 'staff', 'manager', 'director']
            },
        ],
    }

    def __init__(self):
        self.questions = []

    async def load_all(self) -> list[BehavioralQuestion]:
        """Load all behavioral interview questions"""
        all_questions = []

        for competency, questions in self.BEHAVIORAL_QUESTIONS.items():
            for q in questions:
                all_questions.append(BehavioralQuestion(
                    question_text=q['question'],
                    competency=competency,
                    star_guidance=q.get('star_guidance'),
                    follow_ups=q.get('follow_ups', []),
                    good_signals=q.get('good_signals', []),
                    red_flags=q.get('red_flags', []),
                    difficulty=q.get('difficulty', 3),
                    job_roles=q.get('job_roles', []),
                    source=f'curated:behavioral:{competency}'
                ))

        print(f"[BehavioralLoader] Loaded {len(all_questions)} behavioral questions")
        return all_questions

    def get_by_competency(self, competency: str) -> list[dict]:
        """Get questions for a specific competency"""
        return self.BEHAVIORAL_QUESTIONS.get(competency, [])

    def get_competencies(self) -> list[str]:
        """Get list of available competencies"""
        return list(self.BEHAVIORAL_QUESTIONS.keys())


# Test
if __name__ == "__main__":
    async def test():
        loader = BehavioralInterviewLoader()
        questions = await loader.load_all()
        print(f"\nLoaded {len(questions)} questions")

        # Count by competency
        by_comp = {}
        for q in questions:
            by_comp[q.competency] = by_comp.get(q.competency, 0) + 1

        print("\nBy competency:")
        for comp, count in sorted(by_comp.items()):
            print(f"  {comp}: {count}")

    asyncio.run(test())
