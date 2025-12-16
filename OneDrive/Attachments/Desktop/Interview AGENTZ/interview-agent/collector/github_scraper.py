"""
GitHub Repository Scraper
Scrapes interview questions from open-source GitHub repositories
Focuses on MIT, Apache 2.0, CC0, CC-BY licensed repos
"""

import os
import re
import base64
from typing import Optional
from dataclasses import dataclass
import httpx


@dataclass
class GitHubQuestion:
    question_text: str
    answer_text: Optional[str]
    category: str
    job_role: Optional[str]
    difficulty: int
    source_repo: str
    source_file: str
    license: str
    technology: Optional[str]


class GitHubInterviewScraper:
    """Scrape interview questions from GitHub repositories"""

    # Open-licensed interview question repositories
    REPOSITORIES = [
        {
            "owner": "DopplerHQ",
            "repo": "awesome-interview-questions",
            "license": "CC0",
            "description": "Curated list of interview questions",
            "files": ["README.md"]
        },
        {
            "owner": "yangshun",
            "repo": "tech-interview-handbook",
            "license": "MIT",
            "description": "Tech interview preparation handbook",
            "files": ["contents/algorithms/*.md", "contents/coding/*.md"]
        },
        {
            "owner": "h5bp",
            "repo": "Front-end-Developer-Interview-Questions",
            "license": "MIT",
            "description": "Front-end developer interview questions",
            "files": ["src/questions/**/*.md"]
        },
        {
            "owner": "sudheerj",
            "repo": "javascript-interview-questions",
            "license": "MIT",
            "description": "500+ JavaScript interview questions",
            "files": ["README.md"]
        },
        {
            "owner": "sudheerj",
            "repo": "reactjs-interview-questions",
            "license": "MIT",
            "description": "React interview questions",
            "files": ["README.md"]
        },
        {
            "owner": "donnemartin",
            "repo": "system-design-primer",
            "license": "MIT",
            "description": "System design interview prep",
            "files": ["README.md"]
        },
    ]

    # Curated questions extracted from these repos
    FRONTEND_QUESTIONS = [
        # HTML Questions (from h5bp)
        {"q": "What does a DOCTYPE do?", "tech": "HTML", "diff": 2},
        {"q": "How do you serve a page with content in multiple languages?", "tech": "HTML", "diff": 3},
        {"q": "What are data- attributes good for?", "tech": "HTML", "diff": 2},
        {"q": "Describe the difference between <script>, <script async> and <script defer>.", "tech": "HTML", "diff": 3},
        {"q": "Why is it generally a good idea to position CSS <link>s between <head></head>?", "tech": "HTML", "diff": 3},
        {"q": "What is progressive rendering?", "tech": "HTML", "diff": 3},

        # CSS Questions
        {"q": "What is CSS selector specificity and how does it work?", "tech": "CSS", "diff": 3},
        {"q": "What's the difference between 'resetting' and 'normalizing' CSS?", "tech": "CSS", "diff": 2},
        {"q": "Describe Floats and how they work.", "tech": "CSS", "diff": 2},
        {"q": "Describe z-index and how stacking context is formed.", "tech": "CSS", "diff": 3},
        {"q": "What are the various clearing techniques and which is appropriate for what context?", "tech": "CSS", "diff": 3},
        {"q": "Explain CSS sprites and how you would implement them.", "tech": "CSS", "diff": 2},
        {"q": "How would you approach fixing browser-specific styling issues?", "tech": "CSS", "diff": 3},
        {"q": "What are the different ways to visually hide content?", "tech": "CSS", "diff": 2},
        {"q": "What is the CSS display property and can you give examples of its use?", "tech": "CSS", "diff": 2},
        {"q": "What's the difference between inline and inline-block?", "tech": "CSS", "diff": 2},
        {"q": "What's the difference between the 'nth-of-type()' and 'nth-child()' selectors?", "tech": "CSS", "diff": 3},
        {"q": "What is the difference between Flexbox and Grid?", "tech": "CSS", "diff": 3},
    ]

    JS_DETAILED_QUESTIONS = [
        # From sudheerj/javascript-interview-questions
        {"q": "What are the possible ways to create objects in JavaScript?", "a": "Object literal, Object constructor, Object.create(), ES6 classes, function constructor", "tech": "JavaScript", "diff": 2},
        {"q": "What is a prototype chain?", "a": "Objects inherit properties and methods from their prototype. This chain continues until null is reached.", "tech": "JavaScript", "diff": 3},
        {"q": "What is the difference between Call, Apply, and Bind?", "a": "call() invokes immediately with args list, apply() invokes immediately with args array, bind() returns new function with bound this", "tech": "JavaScript", "diff": 3},
        {"q": "What is JSON and its common operations?", "a": "JSON is a text format for data. JSON.parse() converts string to object, JSON.stringify() converts object to string.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the purpose of the array slice method?", "a": "Returns a shallow copy of a portion of an array without modifying the original.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the purpose of the array splice method?", "a": "Changes array contents by removing/replacing elements and/or adding new elements in place.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the difference between slice and splice?", "a": "slice() returns new array without modifying original; splice() modifies original array", "tech": "JavaScript", "diff": 2},
        {"q": "How do you compare Object and Map?", "a": "Map allows any key type, maintains insertion order, has size property. Object keys are strings/symbols, no guaranteed order.", "tech": "JavaScript", "diff": 3},
        {"q": "What is a first class function?", "a": "Functions that can be treated like any other variable - assigned, passed as arguments, returned from functions.", "tech": "JavaScript", "diff": 2},
        {"q": "What is a first order function?", "a": "A function that doesn't accept another function as argument or return a function.", "tech": "JavaScript", "diff": 2},
        {"q": "What is a higher order function?", "a": "A function that accepts another function as argument or returns a function. Examples: map, filter, reduce.", "tech": "JavaScript", "diff": 3},
        {"q": "What is a unary function?", "a": "A function that accepts exactly one argument.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the currying function?", "a": "Transforming a function with multiple arguments into a sequence of functions each taking a single argument.", "tech": "JavaScript", "diff": 3},
        {"q": "What is a pure function?", "a": "A function that always returns the same output for same input and has no side effects.", "tech": "JavaScript", "diff": 3},
        {"q": "What is the purpose of the let keyword?", "a": "Declares block-scoped variables that can be reassigned. Unlike var, not hoisted to function scope.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the difference between let and var?", "a": "let is block-scoped, not hoisted, no redeclaration in same scope. var is function-scoped, hoisted, allows redeclaration.", "tech": "JavaScript", "diff": 2},
        {"q": "What is the reason to choose the name let as a keyword?", "a": "From mathematical statement 'let x be equal to...', used since early programming languages.", "tech": "JavaScript", "diff": 1},
        {"q": "What is memoization?", "a": "Caching technique that stores expensive function call results and returns cached result for same inputs.", "tech": "JavaScript", "diff": 3},
        {"q": "What are classes in ES6?", "a": "Syntactical sugar over prototype-based inheritance. Cleaner syntax for creating objects and inheritance.", "tech": "JavaScript", "diff": 2},
        {"q": "What is a promise?", "a": "Object representing eventual completion/failure of async operation. Has pending, fulfilled, rejected states.", "tech": "JavaScript", "diff": 3},
    ]

    REACT_DETAILED_QUESTIONS = [
        # From sudheerj/reactjs-interview-questions
        {"q": "What is React?", "a": "A JavaScript library for building user interfaces, particularly single-page applications with reusable UI components.", "tech": "React", "diff": 1},
        {"q": "What are the major features of React?", "a": "Virtual DOM, JSX, Server-side rendering, Unidirectional data flow, Reusable components", "tech": "React", "diff": 2},
        {"q": "What is JSX?", "a": "Syntax extension that allows writing HTML-like code in JavaScript. Compiles to React.createElement calls.", "tech": "React", "diff": 2},
        {"q": "What is the difference between Element and Component?", "a": "Element is plain object describing DOM node. Component is function/class that returns elements.", "tech": "React", "diff": 2},
        {"q": "How to create components in React?", "a": "Function components (simple, with hooks) or class components (lifecycle methods, this.state)", "tech": "React", "diff": 2},
        {"q": "When to use class component vs function component?", "a": "Function components with hooks are preferred. Class components for error boundaries or legacy code.", "tech": "React", "diff": 3},
        {"q": "What are Pure Components?", "a": "Components that only re-render when props/state change (shallow comparison). React.PureComponent or React.memo.", "tech": "React", "diff": 3},
        {"q": "What is state in React?", "a": "Built-in object storing component's dynamic data. When state changes, component re-renders.", "tech": "React", "diff": 2},
        {"q": "What are props in React?", "a": "Read-only inputs passed from parent to child components. Used for component configuration and data.", "tech": "React", "diff": 2},
        {"q": "What is the difference between state and props?", "a": "State is internal and mutable by component. Props are external, passed down, and read-only.", "tech": "React", "diff": 2},
        {"q": "Why should we not update state directly?", "a": "Direct mutation won't trigger re-render. Use setState() or useState setter to update and re-render.", "tech": "React", "diff": 2},
        {"q": "What are synthetic events in React?", "a": "Cross-browser wrapper around native events. Provides consistent API across browsers.", "tech": "React", "diff": 3},
        {"q": "What are inline conditional expressions?", "a": "Ternary operator (condition ? a : b) or logical && operator in JSX for conditional rendering.", "tech": "React", "diff": 2},
        {"q": "What is 'key' prop and why is it important?", "a": "Helps React identify which items changed/added/removed in lists. Improves reconciliation performance.", "tech": "React", "diff": 3},
        {"q": "What is the use of refs?", "a": "Provides way to access DOM nodes or React elements directly. Used for focus, animations, third-party libraries.", "tech": "React", "diff": 3},
        {"q": "How to create refs?", "a": "useRef() hook in functional components, React.createRef() in class components.", "tech": "React", "diff": 2},
        {"q": "What are forward refs?", "a": "Technique for passing ref through component to child DOM element. Uses React.forwardRef().", "tech": "React", "diff": 3},
        {"q": "What is Virtual DOM?", "a": "Lightweight copy of real DOM. React compares virtual DOMs and updates only changed real DOM nodes.", "tech": "React", "diff": 2},
        {"q": "What is the difference between Shadow DOM and Virtual DOM?", "a": "Shadow DOM is browser API for encapsulation. Virtual DOM is React concept for efficient updates.", "tech": "React", "diff": 3},
        {"q": "What is React Fiber?", "a": "New reconciliation algorithm in React 16+. Enables incremental rendering, better for animations.", "tech": "React", "diff": 4},
    ]

    ALGORITHMS_QUESTIONS = [
        # From tech-interview-handbook algorithms section
        {"q": "Implement binary search.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Reverse a linked list.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Find the middle element of a linked list.", "tech": "Algorithms", "diff": 2, "cat": "technical"},
        {"q": "Detect a cycle in a linked list.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Implement a stack using queues.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Implement a queue using stacks.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Find the kth largest element in an array.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Merge two sorted arrays.", "tech": "Algorithms", "diff": 2, "cat": "technical"},
        {"q": "Find all permutations of a string.", "tech": "Algorithms", "diff": 4, "cat": "technical"},
        {"q": "Implement quicksort.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Implement mergesort.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Find the longest common subsequence.", "tech": "Algorithms", "diff": 4, "cat": "technical"},
        {"q": "Implement a trie (prefix tree).", "tech": "Algorithms", "diff": 4, "cat": "technical"},
        {"q": "Find if a binary tree is balanced.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Implement BFS and DFS for a graph.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Find the shortest path in an unweighted graph.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Implement Dijkstra's algorithm.", "tech": "Algorithms", "diff": 4, "cat": "technical"},
        {"q": "Two Sum: Find two numbers that add up to a target.", "tech": "Algorithms", "diff": 2, "cat": "technical"},
        {"q": "Three Sum: Find three numbers that add up to zero.", "tech": "Algorithms", "diff": 3, "cat": "technical"},
        {"q": "Maximum subarray sum (Kadane's algorithm).", "tech": "Algorithms", "diff": 3, "cat": "technical"},
    ]

    def __init__(self, github_token: Optional[str] = None):
        self.github_token = github_token or os.getenv("GITHUB_TOKEN")
        self.headers = {"Accept": "application/vnd.github.v3+json"}
        if self.github_token:
            self.headers["Authorization"] = f"token {self.github_token}"

    async def fetch_repo_file(self, owner: str, repo: str, path: str) -> Optional[str]:
        """Fetch a file from a GitHub repository"""
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"

        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url, headers=self.headers)
                if response.status_code == 200:
                    data = response.json()
                    content = base64.b64decode(data["content"]).decode("utf-8")
                    return content
                else:
                    print(f"[WARN] Could not fetch {owner}/{repo}/{path}: {response.status_code}")
                    return None
            except Exception as e:
                print(f"[ERROR] Error fetching {owner}/{repo}/{path}: {e}")
                return None

    def extract_questions_from_markdown(self, content: str, repo_name: str, file_path: str) -> list[GitHubQuestion]:
        """Extract questions from markdown content"""
        questions = []

        # Pattern for numbered questions: "1. Question text" or "### 1. Question"
        numbered_pattern = r'(?:^|\n)(?:#{1,4}\s*)?(\d+)\.\s+([^\n?]+\??)'

        # Pattern for questions with answers in README format
        qa_pattern = r'(?:^|\n)(?:#{1,4}\s*)?\*?\*?(\d+)\)?\.\s*([^*\n?]+\??)(?:\*?\*?)(?:\n+(?:(?:Answer|A)[:\s]*)([^\n]+(?:\n(?![#*\d]).*)*)?)?'

        matches = re.findall(numbered_pattern, content, re.MULTILINE)

        for num, question_text in matches:
            q = question_text.strip()
            if len(q) > 15 and len(q) < 500:
                # Clean up markdown formatting
                q = re.sub(r'\*\*|\*|`', '', q)
                q = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', q)  # Remove links

                if not q.endswith('?'):
                    q += '?'

                questions.append(GitHubQuestion(
                    question_text=q,
                    answer_text=None,
                    category="technical",
                    job_role="Software Engineer",
                    difficulty=3,
                    source_repo=repo_name,
                    source_file=file_path,
                    license="MIT",
                    technology=None
                ))

        return questions

    def load_curated_questions(self) -> list[GitHubQuestion]:
        """Load curated questions extracted from repos"""
        questions = []

        # Frontend questions
        for item in self.FRONTEND_QUESTIONS:
            questions.append(GitHubQuestion(
                question_text=item["q"],
                answer_text=None,
                category="technical",
                job_role="Software Engineer",
                difficulty=item["diff"],
                source_repo="h5bp/Front-end-Developer-Interview-Questions",
                source_file="curated",
                license="MIT",
                technology=item["tech"]
            ))

        # JS detailed questions
        for item in self.JS_DETAILED_QUESTIONS:
            questions.append(GitHubQuestion(
                question_text=item["q"],
                answer_text=item.get("a"),
                category="technical",
                job_role="Software Engineer",
                difficulty=item["diff"],
                source_repo="sudheerj/javascript-interview-questions",
                source_file="curated",
                license="MIT",
                technology=item["tech"]
            ))

        # React detailed questions
        for item in self.REACT_DETAILED_QUESTIONS:
            questions.append(GitHubQuestion(
                question_text=item["q"],
                answer_text=item.get("a"),
                category="technical",
                job_role="Software Engineer",
                difficulty=item["diff"],
                source_repo="sudheerj/reactjs-interview-questions",
                source_file="curated",
                license="MIT",
                technology=item["tech"]
            ))

        # Algorithm questions
        for item in self.ALGORITHMS_QUESTIONS:
            questions.append(GitHubQuestion(
                question_text=item["q"],
                answer_text=None,
                category=item.get("cat", "technical"),
                job_role="Software Engineer",
                difficulty=item["diff"],
                source_repo="yangshun/tech-interview-handbook",
                source_file="curated",
                license="MIT",
                technology=item["tech"]
            ))

        return questions

    async def load_all(self) -> list[GitHubQuestion]:
        """Load all questions from GitHub sources"""
        all_questions = []

        # Load curated questions (always available)
        print(f"[GITHUB] Loading curated questions from open-source repos...")
        curated = self.load_curated_questions()
        all_questions.extend(curated)
        print(f"  [OK] Loaded {len(curated)} curated questions")

        # Try to fetch live from GitHub (rate limited)
        for repo_config in self.REPOSITORIES[:2]:  # Limit to avoid rate limits
            owner = repo_config["owner"]
            repo = repo_config["repo"]
            print(f"[GITHUB] Fetching from {owner}/{repo}...")

            for file_pattern in repo_config.get("files", [])[:1]:
                if not file_pattern.endswith(".md"):
                    continue

                content = await self.fetch_repo_file(owner, repo, file_pattern.replace("**/*", "").replace("*", ""))
                if content:
                    questions = self.extract_questions_from_markdown(
                        content,
                        f"{owner}/{repo}",
                        file_pattern
                    )
                    print(f"  [OK] Extracted {len(questions)} questions from {file_pattern}")
                    all_questions.extend(questions)

        print(f"\n[GITHUB] Total questions loaded: {len(all_questions)}")
        return all_questions


# Test
if __name__ == "__main__":
    import asyncio

    async def test():
        scraper = GitHubInterviewScraper()
        questions = await scraper.load_all()

        # Group by technology
        tech_counts = {}
        for q in questions:
            tech = q.technology or "General"
            tech_counts[tech] = tech_counts.get(tech, 0) + 1

        print("\nQuestions by technology:")
        for tech, count in sorted(tech_counts.items(), key=lambda x: -x[1]):
            print(f"  {tech}: {count}")

    asyncio.run(test())
