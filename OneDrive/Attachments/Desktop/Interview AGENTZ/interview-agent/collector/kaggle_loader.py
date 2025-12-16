"""
Kaggle Dataset Loader
Downloads and parses interview question datasets from Kaggle
Focuses on open-licensed datasets (MIT, CC0)
"""

import os
import json
import csv
import zipfile
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
import httpx


@dataclass
class KaggleQuestion:
    question_text: str
    answer_text: Optional[str]
    category: str
    job_role: Optional[str]
    difficulty: int
    source_dataset: str
    license: str


class KaggleDatasetLoader:
    """Load interview questions from Kaggle datasets"""

    # Curated list of open-licensed interview datasets
    DATASETS = [
        {
            "name": "syedmharis/software-engineering-interview-questions",
            "license": "MIT",
            "description": "Software engineering interview questions",
            "job_roles": ["Software Engineer"],
            "category": "technical"
        },
        {
            "name": "saramahmmudi/hr-interview-questions-and-ideal-answers",
            "license": "CC0",
            "description": "250K HR interview questions and ideal answers",
            "job_roles": None,  # General
            "category": "behavioral"
        },
        {
            "name": "kapoorprakhar/common-interview-questions",
            "license": "CC0",
            "description": "Common interview questions",
            "job_roles": None,
            "category": "general"
        },
    ]

    # Fallback curated questions if Kaggle API not available
    CURATED_SOFTWARE_ENGINEERING = [
        {"q": "What is the difference between a stack and a queue?", "a": "A stack follows LIFO (Last In First Out) while a queue follows FIFO (First In First Out).", "cat": "technical", "diff": 2},
        {"q": "Explain the concept of Object-Oriented Programming.", "a": "OOP is a programming paradigm based on objects containing data and code. Key principles: encapsulation, inheritance, polymorphism, abstraction.", "cat": "technical", "diff": 2},
        {"q": "What is a REST API?", "a": "REST (Representational State Transfer) is an architectural style for APIs using HTTP methods (GET, POST, PUT, DELETE) to perform CRUD operations on resources.", "cat": "technical", "diff": 2},
        {"q": "Explain the difference between SQL and NoSQL databases.", "a": "SQL databases are relational, use structured schemas, and support ACID transactions. NoSQL databases are non-relational, schema-flexible, and optimized for specific data models (document, key-value, graph).", "cat": "technical", "diff": 3},
        {"q": "What is Big O notation and why is it important?", "a": "Big O notation describes the upper bound of algorithm complexity. It helps evaluate and compare algorithm efficiency in terms of time and space as input size grows.", "cat": "technical", "diff": 3},
        {"q": "Explain how you would design a URL shortening service.", "a": "Key components: hash function for generating short codes, database for mapping, redirect service, analytics tracking. Consider: collision handling, custom URLs, expiration, scalability.", "cat": "technical", "diff": 4},
        {"q": "What is the difference between a process and a thread?", "a": "A process is an independent execution unit with its own memory space. A thread is a lightweight unit within a process that shares memory with other threads.", "cat": "technical", "diff": 3},
        {"q": "Explain dependency injection and its benefits.", "a": "DI is a design pattern where dependencies are provided to a class rather than created inside it. Benefits: loose coupling, easier testing, better maintainability.", "cat": "technical", "diff": 3},
        {"q": "What are microservices and when would you use them?", "a": "Microservices architecture breaks applications into small, independent services. Use when: need independent scaling, different tech stacks, team autonomy, or complex domains.", "cat": "technical", "diff": 4},
        {"q": "Explain the CAP theorem.", "a": "CAP states distributed systems can only guarantee two of three: Consistency, Availability, Partition tolerance. Since partitions are inevitable, choose between CP or AP.", "cat": "technical", "diff": 4},
        {"q": "What is caching and what caching strategies do you know?", "a": "Caching stores frequently accessed data in fast storage. Strategies: write-through, write-back, write-around. Eviction policies: LRU, LFU, FIFO.", "cat": "technical", "diff": 3},
        {"q": "How would you handle a memory leak in production?", "a": "Steps: identify symptoms (increasing memory), use profiling tools, analyze heap dumps, find allocation patterns, fix root cause, deploy fix, monitor.", "cat": "technical", "diff": 4},
    ]

    CURATED_HR_BEHAVIORAL = [
        {"q": "Tell me about a time you had to deal with a difficult coworker.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe a situation where you had to meet a tight deadline.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Tell me about a time you failed at something.", "a": None, "cat": "behavioral", "diff": 4},
        {"q": "Describe a project you're most proud of.", "a": None, "cat": "behavioral", "diff": 2},
        {"q": "Tell me about a time you had to persuade someone.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe a situation where you had to learn something new quickly.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Tell me about a time you went above and beyond.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe a time when you had to make a decision with incomplete information.", "a": None, "cat": "behavioral", "diff": 4},
        {"q": "Tell me about a time you received constructive criticism.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe how you handle stress and pressure.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Tell me about a time you showed leadership.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe a situation where you had to resolve a conflict.", "a": None, "cat": "behavioral", "diff": 4},
        {"q": "Tell me about a time you had to adapt to change.", "a": None, "cat": "behavioral", "diff": 3},
        {"q": "Describe your biggest professional achievement.", "a": None, "cat": "behavioral", "diff": 2},
        {"q": "Tell me about a time you made a mistake at work.", "a": None, "cat": "behavioral", "diff": 4},
    ]

    CURATED_GENERAL = [
        {"q": "Tell me about yourself.", "a": None, "cat": "general", "diff": 2},
        {"q": "Why are you interested in this position?", "a": None, "cat": "general", "diff": 2},
        {"q": "What are your greatest strengths?", "a": None, "cat": "general", "diff": 2},
        {"q": "What is your biggest weakness?", "a": None, "cat": "general", "diff": 3},
        {"q": "Where do you see yourself in 5 years?", "a": None, "cat": "general", "diff": 3},
        {"q": "Why are you leaving your current job?", "a": None, "cat": "general", "diff": 3},
        {"q": "What do you know about our company?", "a": None, "cat": "general", "diff": 2},
        {"q": "What are your salary expectations?", "a": None, "cat": "general", "diff": 3},
        {"q": "Why should we hire you?", "a": None, "cat": "general", "diff": 3},
        {"q": "What motivates you?", "a": None, "cat": "general", "diff": 2},
        {"q": "How do you handle failure?", "a": None, "cat": "general", "diff": 3},
        {"q": "What is your ideal work environment?", "a": None, "cat": "general", "diff": 2},
        {"q": "Do you have any questions for us?", "a": None, "cat": "general", "diff": 1},
    ]

    def __init__(self, kaggle_username: Optional[str] = None, kaggle_key: Optional[str] = None):
        self.kaggle_username = kaggle_username or os.getenv("KAGGLE_USERNAME")
        self.kaggle_key = kaggle_key or os.getenv("KAGGLE_KEY")
        self.data_dir = Path(__file__).parent.parent / "data" / "kaggle"
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def download_dataset(self, dataset_name: str) -> Optional[Path]:
        """Download a Kaggle dataset"""
        if not self.kaggle_username or not self.kaggle_key:
            print(f"[WARN] Kaggle credentials not set, using curated fallback")
            return None

        try:
            import kaggle
            kaggle.api.authenticate()
            kaggle.api.dataset_download_files(
                dataset_name,
                path=str(self.data_dir),
                unzip=True
            )
            return self.data_dir
        except Exception as e:
            print(f"[ERROR] Failed to download {dataset_name}: {e}")
            return None

    def parse_csv_questions(self, file_path: Path, config: dict) -> list[KaggleQuestion]:
        """Parse questions from a CSV file"""
        questions = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Try common column names
                    q_text = row.get('question') or row.get('Question') or row.get('q') or row.get('text')
                    a_text = row.get('answer') or row.get('Answer') or row.get('a') or row.get('ideal_answer')

                    if q_text and len(q_text) > 10:
                        questions.append(KaggleQuestion(
                            question_text=q_text.strip(),
                            answer_text=a_text.strip() if a_text else None,
                            category=config.get("category", "general"),
                            job_role=config.get("job_roles", [None])[0] if config.get("job_roles") else None,
                            difficulty=3,
                            source_dataset=config["name"],
                            license=config["license"]
                        ))
        except Exception as e:
            print(f"[ERROR] Failed to parse {file_path}: {e}")

        return questions

    def load_curated_questions(self) -> list[KaggleQuestion]:
        """Load curated questions (fallback when Kaggle API not available)"""
        questions = []

        # Software Engineering questions
        for item in self.CURATED_SOFTWARE_ENGINEERING:
            questions.append(KaggleQuestion(
                question_text=item["q"],
                answer_text=item.get("a"),
                category=item["cat"],
                job_role="Software Engineer",
                difficulty=item["diff"],
                source_dataset="curated-software-engineering",
                license="CC0"
            ))

        # HR/Behavioral questions
        for item in self.CURATED_HR_BEHAVIORAL:
            questions.append(KaggleQuestion(
                question_text=item["q"],
                answer_text=item.get("a"),
                category=item["cat"],
                job_role=None,  # General
                difficulty=item["diff"],
                source_dataset="curated-hr-behavioral",
                license="CC0"
            ))

        # General questions
        for item in self.CURATED_GENERAL:
            questions.append(KaggleQuestion(
                question_text=item["q"],
                answer_text=item.get("a"),
                category=item["cat"],
                job_role=None,
                difficulty=item["diff"],
                source_dataset="curated-general",
                license="CC0"
            ))

        return questions

    async def load_all(self) -> list[KaggleQuestion]:
        """Load questions from all configured Kaggle datasets"""
        all_questions = []

        # Try Kaggle API first
        for dataset_config in self.DATASETS:
            print(f"[KAGGLE] Loading: {dataset_config['name']}")
            dataset_path = self.download_dataset(dataset_config["name"])

            if dataset_path:
                # Find CSV files in downloaded data
                csv_files = list(dataset_path.glob("**/*.csv"))
                for csv_file in csv_files:
                    questions = self.parse_csv_questions(csv_file, dataset_config)
                    print(f"  [OK] Loaded {len(questions)} questions from {csv_file.name}")
                    all_questions.extend(questions)

        # Always add curated questions as baseline
        print(f"[KAGGLE] Loading curated baseline questions...")
        curated = self.load_curated_questions()
        all_questions.extend(curated)
        print(f"  [OK] Loaded {len(curated)} curated questions")

        print(f"\n[KAGGLE] Total questions loaded: {len(all_questions)}")
        return all_questions


# Test
if __name__ == "__main__":
    import asyncio

    async def test():
        loader = KaggleDatasetLoader()
        questions = await loader.load_all()
        print(f"\nSample questions:")
        for q in questions[:5]:
            print(f"  [{q.category}] {q.question_text[:60]}...")

    asyncio.run(test())
