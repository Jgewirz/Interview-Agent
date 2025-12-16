"""
HuggingFace Dataset Loader
Loads interview question datasets from HuggingFace Hub
"""

import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class HFQuestion:
    question_text: str
    answer_text: Optional[str]
    category: str
    job_role: Optional[str]
    difficulty: int
    source_dataset: str
    technology: Optional[str]  # For tech-specific questions


class HuggingFaceLoader:
    """Load interview questions from HuggingFace datasets"""

    # Datasets to load
    DATASETS = [
        {
            "name": "ali-alkhars/interviews",
            "description": "Software engineering interview questions aggregated from multiple sources",
            "default_category": "technical",
            "default_role": "Software Engineer"
        },
    ]

    # Curated tech interview questions (from the HF dataset sources)
    # These cover: Java, Angular, Vue, React, JavaScript, Python, etc.

    JAVA_QUESTIONS = [
        {"q": "What is the difference between JDK, JRE, and JVM?", "diff": 2},
        {"q": "Explain the concept of inheritance in Java.", "diff": 2},
        {"q": "What is the difference between an interface and an abstract class?", "diff": 3},
        {"q": "Explain the Java Memory Model.", "diff": 4},
        {"q": "What are the differences between HashMap and ConcurrentHashMap?", "diff": 3},
        {"q": "Explain garbage collection in Java.", "diff": 3},
        {"q": "What is the difference between checked and unchecked exceptions?", "diff": 2},
        {"q": "Explain the SOLID principles with examples.", "diff": 4},
        {"q": "What is the volatile keyword in Java?", "diff": 3},
        {"q": "Explain the difference between == and equals() in Java.", "diff": 2},
        {"q": "What are Java Streams and how do you use them?", "diff": 3},
        {"q": "Explain the concept of multithreading in Java.", "diff": 3},
        {"q": "What is dependency injection and how does Spring implement it?", "diff": 3},
        {"q": "Explain the difference between ArrayList and LinkedList.", "diff": 2},
        {"q": "What are design patterns? Name a few you have used.", "diff": 3},
    ]

    JAVASCRIPT_QUESTIONS = [
        {"q": "Explain the difference between var, let, and const.", "diff": 2},
        {"q": "What is closure in JavaScript?", "diff": 3},
        {"q": "Explain the event loop in JavaScript.", "diff": 4},
        {"q": "What is the difference between == and === in JavaScript?", "diff": 2},
        {"q": "Explain prototypal inheritance in JavaScript.", "diff": 3},
        {"q": "What are Promises and how do they work?", "diff": 3},
        {"q": "Explain async/await and how it differs from Promises.", "diff": 3},
        {"q": "What is hoisting in JavaScript?", "diff": 2},
        {"q": "Explain the this keyword in different contexts.", "diff": 3},
        {"q": "What are higher-order functions? Give examples.", "diff": 3},
        {"q": "Explain the difference between null and undefined.", "diff": 2},
        {"q": "What is the difference between call(), apply(), and bind()?", "diff": 3},
        {"q": "Explain debouncing and throttling.", "diff": 3},
        {"q": "What is the DOM and how does JavaScript interact with it?", "diff": 2},
        {"q": "Explain the module system in JavaScript (CommonJS vs ES Modules).", "diff": 3},
    ]

    REACT_QUESTIONS = [
        {"q": "What is the Virtual DOM and how does React use it?", "diff": 2},
        {"q": "Explain the component lifecycle in React.", "diff": 3},
        {"q": "What are React Hooks? Name the most common ones.", "diff": 2},
        {"q": "Explain the difference between state and props.", "diff": 2},
        {"q": "What is the useEffect hook and when do you use it?", "diff": 3},
        {"q": "Explain the Context API and when to use it vs Redux.", "diff": 3},
        {"q": "What are controlled vs uncontrolled components?", "diff": 3},
        {"q": "How do you optimize performance in React applications?", "diff": 4},
        {"q": "Explain React.memo and useMemo. When would you use each?", "diff": 3},
        {"q": "What is the difference between class components and functional components?", "diff": 2},
        {"q": "Explain how React handles forms and form validation.", "diff": 3},
        {"q": "What are Higher-Order Components (HOCs)?", "diff": 3},
        {"q": "Explain the useCallback hook and its use cases.", "diff": 3},
        {"q": "How does React handle routing? Compare React Router approaches.", "diff": 3},
        {"q": "What is server-side rendering and why would you use it?", "diff": 4},
    ]

    PYTHON_QUESTIONS = [
        {"q": "What is the difference between a list and a tuple in Python?", "diff": 2},
        {"q": "Explain Python decorators and give an example.", "diff": 3},
        {"q": "What are *args and **kwargs?", "diff": 2},
        {"q": "Explain the Global Interpreter Lock (GIL) in Python.", "diff": 4},
        {"q": "What is the difference between deep copy and shallow copy?", "diff": 3},
        {"q": "Explain list comprehension and when to use it.", "diff": 2},
        {"q": "What are generators and how do they differ from regular functions?", "diff": 3},
        {"q": "Explain the concept of context managers (with statement).", "diff": 3},
        {"q": "What is the difference between @staticmethod and @classmethod?", "diff": 3},
        {"q": "Explain how Python handles memory management.", "diff": 4},
        {"q": "What are dunder methods? Give examples.", "diff": 3},
        {"q": "Explain the difference between is and == in Python.", "diff": 2},
        {"q": "What is monkey patching in Python?", "diff": 3},
        {"q": "Explain async/await in Python.", "diff": 3},
        {"q": "What are virtual environments and why are they important?", "diff": 2},
    ]

    SQL_QUESTIONS = [
        {"q": "What is the difference between INNER JOIN and LEFT JOIN?", "diff": 2},
        {"q": "Explain database normalization and its forms.", "diff": 3},
        {"q": "What is an index and when should you use one?", "diff": 3},
        {"q": "Explain ACID properties in databases.", "diff": 3},
        {"q": "What is the difference between WHERE and HAVING clauses?", "diff": 2},
        {"q": "Explain the difference between clustered and non-clustered indexes.", "diff": 3},
        {"q": "What is a stored procedure and when would you use one?", "diff": 3},
        {"q": "Explain database transactions and isolation levels.", "diff": 4},
        {"q": "What is SQL injection and how do you prevent it?", "diff": 3},
        {"q": "Explain the difference between DELETE, TRUNCATE, and DROP.", "diff": 2},
        {"q": "What are views in SQL and why would you use them?", "diff": 2},
        {"q": "Explain query optimization techniques.", "diff": 4},
        {"q": "What is a deadlock and how can you prevent it?", "diff": 4},
        {"q": "Explain the difference between UNION and UNION ALL.", "diff": 2},
        {"q": "What are CTEs (Common Table Expressions) and when would you use them?", "diff": 3},
    ]

    ANGULAR_QUESTIONS = [
        {"q": "What is the difference between Angular and AngularJS?", "diff": 2},
        {"q": "Explain the Angular component lifecycle hooks.", "diff": 3},
        {"q": "What is dependency injection in Angular?", "diff": 3},
        {"q": "Explain the difference between template-driven and reactive forms.", "diff": 3},
        {"q": "What are Angular services and how do you create one?", "diff": 2},
        {"q": "Explain observables and RxJS in Angular.", "diff": 3},
        {"q": "What is change detection in Angular and how does it work?", "diff": 4},
        {"q": "Explain Angular routing and lazy loading.", "diff": 3},
        {"q": "What are pipes in Angular? How do you create custom pipes?", "diff": 3},
        {"q": "Explain the difference between ngIf and hidden attribute.", "diff": 2},
    ]

    VUE_QUESTIONS = [
        {"q": "Explain the Vue.js reactivity system.", "diff": 3},
        {"q": "What is the difference between computed properties and methods?", "diff": 2},
        {"q": "Explain the Vue component lifecycle.", "diff": 3},
        {"q": "What is Vuex and when would you use it?", "diff": 3},
        {"q": "Explain the difference between v-if and v-show.", "diff": 2},
        {"q": "What are mixins in Vue.js?", "diff": 3},
        {"q": "Explain Vue.js slots and scoped slots.", "diff": 3},
        {"q": "How does Vue handle two-way data binding?", "diff": 2},
        {"q": "What is the Composition API in Vue 3?", "diff": 3},
        {"q": "Explain Vue Router and navigation guards.", "diff": 3},
    ]

    SYSTEM_DESIGN_QUESTIONS = [
        {"q": "How would you design a URL shortening service like bit.ly?", "diff": 4},
        {"q": "Design a social media news feed system.", "diff": 5},
        {"q": "How would you design a chat application like WhatsApp?", "diff": 5},
        {"q": "Design a video streaming service like Netflix.", "diff": 5},
        {"q": "How would you design a rate limiter?", "diff": 4},
        {"q": "Design a distributed cache system.", "diff": 4},
        {"q": "How would you design an e-commerce platform like Amazon?", "diff": 5},
        {"q": "Design a search autocomplete system.", "diff": 4},
        {"q": "How would you design a notification system?", "diff": 4},
        {"q": "Design a file storage service like Dropbox.", "diff": 5},
        {"q": "How would you design a load balancer?", "diff": 4},
        {"q": "Design a metrics and monitoring system.", "diff": 4},
        {"q": "How would you design a web crawler?", "diff": 4},
        {"q": "Design a ride-sharing service like Uber.", "diff": 5},
        {"q": "How would you design a recommendation system?", "diff": 5},
    ]

    def __init__(self, hf_token: Optional[str] = None):
        self.hf_token = hf_token or os.getenv("HF_TOKEN")

    def load_from_hub(self, dataset_name: str) -> list[dict]:
        """Load dataset from HuggingFace Hub"""
        try:
            from datasets import load_dataset
            dataset = load_dataset(dataset_name, token=self.hf_token)
            return list(dataset['train'])
        except Exception as e:
            print(f"[WARN] Could not load from HF Hub: {e}")
            return []

    def load_curated_questions(self) -> list[HFQuestion]:
        """Load all curated technical questions"""
        questions = []

        tech_sets = [
            (self.JAVA_QUESTIONS, "Java"),
            (self.JAVASCRIPT_QUESTIONS, "JavaScript"),
            (self.REACT_QUESTIONS, "React"),
            (self.PYTHON_QUESTIONS, "Python"),
            (self.SQL_QUESTIONS, "SQL"),
            (self.ANGULAR_QUESTIONS, "Angular"),
            (self.VUE_QUESTIONS, "Vue.js"),
            (self.SYSTEM_DESIGN_QUESTIONS, "System Design"),
        ]

        for q_set, tech in tech_sets:
            for item in q_set:
                questions.append(HFQuestion(
                    question_text=item["q"],
                    answer_text=None,
                    category="technical",
                    job_role="Software Engineer",
                    difficulty=item["diff"],
                    source_dataset="huggingface-curated",
                    technology=tech
                ))

        return questions

    async def load_all(self) -> list[HFQuestion]:
        """Load all questions from HuggingFace sources"""
        all_questions = []

        # Try loading from HuggingFace Hub
        for dataset_config in self.DATASETS:
            print(f"[HF] Loading: {dataset_config['name']}")
            data = self.load_from_hub(dataset_config['name'])

            if data:
                for item in data:
                    q_text = item.get('question') or item.get('text')
                    if q_text and len(q_text) > 10:
                        all_questions.append(HFQuestion(
                            question_text=q_text,
                            answer_text=item.get('answer'),
                            category=dataset_config['default_category'],
                            job_role=dataset_config['default_role'],
                            difficulty=3,
                            source_dataset=dataset_config['name'],
                            technology=item.get('technology')
                        ))
                print(f"  [OK] Loaded {len(data)} questions")

        # Always load curated tech questions
        print(f"[HF] Loading curated tech questions...")
        curated = self.load_curated_questions()
        all_questions.extend(curated)
        print(f"  [OK] Loaded {len(curated)} curated tech questions")

        print(f"\n[HF] Total questions loaded: {len(all_questions)}")
        return all_questions


# Test
if __name__ == "__main__":
    import asyncio

    async def test():
        loader = HuggingFaceLoader()
        questions = await loader.load_all()

        # Group by technology
        tech_counts = {}
        for q in questions:
            tech = q.technology or "General"
            tech_counts[tech] = tech_counts.get(tech, 0) + 1

        print("\nQuestions by technology:")
        for tech, count in sorted(tech_counts.items()):
            print(f"  {tech}: {count}")

    asyncio.run(test())
