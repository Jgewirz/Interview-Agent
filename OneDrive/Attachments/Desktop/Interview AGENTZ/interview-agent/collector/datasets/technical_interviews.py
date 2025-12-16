"""
Technical Interview Dataset Loaders
Loads technical interview questions from Kaggle, LeetCode, and other sources
"""

import re
import json
import asyncio
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

import httpx


class Difficulty(Enum):
    EASY = 1
    MEDIUM = 3
    HARD = 5


@dataclass
class TechnicalQuestion:
    """Technical interview question with metadata"""
    question_text: str
    answer_text: Optional[str] = None
    category: str = 'technical'
    subcategory: Optional[str] = None  # algorithms, system_design, databases, etc.
    difficulty: int = 3
    company: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    source: str = ''
    language: Optional[str] = None  # python, java, sql, etc.
    time_complexity: Optional[str] = None
    space_complexity: Optional[str] = None


class TechnicalInterviewLoader:
    """
    Loads technical interview questions from multiple sources:
    - Software engineering questions
    - LeetCode-style coding problems
    - System design questions
    - Database/SQL questions
    """

    # Curated software engineering interview questions
    SOFTWARE_ENGINEERING_QUESTIONS = [
        # Data Structures
        {
            'question': 'Explain the difference between an array and a linked list. When would you use each?',
            'answer': 'Arrays provide O(1) random access but O(n) insertion/deletion. Linked lists provide O(1) insertion/deletion at known positions but O(n) access. Use arrays when you need fast access by index; use linked lists when you need frequent insertions/deletions.',
            'subcategory': 'data_structures',
            'difficulty': 2,
            'tags': ['arrays', 'linked-lists', 'fundamentals']
        },
        {
            'question': 'What is a hash table and how does it handle collisions?',
            'answer': 'A hash table maps keys to values using a hash function. Collisions occur when two keys hash to the same index. Common resolution strategies: chaining (linked lists at each bucket), open addressing (linear/quadratic probing), or double hashing.',
            'subcategory': 'data_structures',
            'difficulty': 3,
            'tags': ['hash-tables', 'collision-resolution']
        },
        {
            'question': 'Explain the difference between a stack and a queue. Give real-world examples of each.',
            'answer': 'Stack is LIFO (Last In First Out) - like a stack of plates. Queue is FIFO (First In First Out) - like a line at a store. Stacks: undo operations, function call stack. Queues: print jobs, message queues, BFS.',
            'subcategory': 'data_structures',
            'difficulty': 2,
            'tags': ['stacks', 'queues', 'fundamentals']
        },
        {
            'question': 'What is a binary search tree? What is its time complexity for search, insert, and delete operations?',
            'answer': 'A BST is a binary tree where left children are smaller and right children are larger than the parent. Average case: O(log n) for search, insert, delete. Worst case (unbalanced): O(n). Self-balancing trees (AVL, Red-Black) maintain O(log n).',
            'subcategory': 'data_structures',
            'difficulty': 3,
            'tags': ['trees', 'binary-search-tree', 'complexity']
        },
        {
            'question': 'Explain the difference between a heap and a binary search tree.',
            'answer': 'Heap: parent is always greater (max-heap) or smaller (min-heap) than children. Used for priority queues. O(1) find-min/max, O(log n) insert/delete. BST: left < parent < right ordering. Used for sorted data. O(log n) search. Heap is not sorted; BST maintains sorted order.',
            'subcategory': 'data_structures',
            'difficulty': 3,
            'tags': ['heaps', 'binary-search-tree', 'comparison']
        },

        # Algorithms
        {
            'question': 'Explain the difference between BFS and DFS. When would you use each?',
            'answer': 'BFS explores level by level using a queue, finds shortest path in unweighted graphs. DFS explores as deep as possible using stack/recursion, uses less memory for deep graphs. Use BFS for shortest path; DFS for topological sort, cycle detection, maze solving.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['graph-algorithms', 'bfs', 'dfs']
        },
        {
            'question': 'What is dynamic programming? Give an example problem.',
            'answer': 'DP solves complex problems by breaking them into overlapping subproblems, storing results to avoid recomputation. Key: optimal substructure + overlapping subproblems. Example: Fibonacci - f(n) = f(n-1) + f(n-2). Store previous values instead of recalculating.',
            'subcategory': 'algorithms',
            'difficulty': 4,
            'tags': ['dynamic-programming', 'optimization']
        },
        {
            'question': 'Explain the difference between merge sort and quicksort. What are their time/space complexities?',
            'answer': 'Merge sort: always O(n log n), stable, O(n) space (divide, sort, merge). Quicksort: average O(n log n), worst O(n²), O(log n) space, in-place. Merge sort for linked lists and stability; quicksort for arrays due to cache efficiency.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['sorting', 'merge-sort', 'quicksort']
        },
        {
            'question': 'How would you detect a cycle in a linked list?',
            'answer': 'Floyd\'s cycle detection (tortoise and hare): Use two pointers, slow moves 1 step, fast moves 2 steps. If they meet, there\'s a cycle. To find cycle start: reset slow to head, move both 1 step until they meet. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['linked-lists', 'cycle-detection', 'two-pointers']
        },
        {
            'question': 'What is the time complexity of binary search? Can you implement it?',
            'answer': 'O(log n) time, O(1) space. Works on sorted arrays. Compare middle element with target; if smaller search right half, if larger search left half. Implementation: while left <= right: mid = (left + right) // 2; compare and adjust bounds.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['binary-search', 'searching']
        },

        # System Design
        {
            'question': 'How would you design a URL shortening service like bit.ly?',
            'answer': 'Key components: 1) Base62 encoding for short URLs, 2) Database to store mappings (NoSQL for scale), 3) Cache layer (Redis) for hot URLs, 4) Load balancer for traffic distribution, 5) Analytics service. Consider: collision handling, custom URLs, expiration, rate limiting.',
            'subcategory': 'system_design',
            'difficulty': 4,
            'tags': ['url-shortener', 'distributed-systems', 'caching']
        },
        {
            'question': 'Design a rate limiter. What algorithms would you consider?',
            'answer': 'Algorithms: 1) Token bucket - tokens added at fixed rate, requests consume tokens. 2) Leaky bucket - requests queue and process at fixed rate. 3) Fixed window - count requests per time window. 4) Sliding window - weighted combination. Consider: distributed rate limiting, Redis for state.',
            'subcategory': 'system_design',
            'difficulty': 4,
            'tags': ['rate-limiter', 'distributed-systems', 'algorithms']
        },
        {
            'question': 'How would you design a distributed cache like Redis?',
            'answer': 'Key components: 1) In-memory data store, 2) Consistent hashing for distribution, 3) Replication for availability, 4) LRU/LFU eviction policies, 5) Persistence (RDB snapshots, AOF logs). Consider: cache invalidation, thundering herd, hot keys.',
            'subcategory': 'system_design',
            'difficulty': 5,
            'tags': ['caching', 'distributed-systems', 'redis']
        },
        {
            'question': 'Design a notification system that can handle millions of users.',
            'answer': 'Components: 1) API Gateway for intake, 2) Message queue (Kafka) for reliability, 3) Notification service workers, 4) User preference service, 5) Rate limiter, 6) Multiple channels (push, email, SMS). Consider: prioritization, batching, retry logic, device token management.',
            'subcategory': 'system_design',
            'difficulty': 4,
            'tags': ['notifications', 'message-queues', 'scale']
        },
        {
            'question': 'How would you design a real-time chat application?',
            'answer': 'Components: 1) WebSocket servers for real-time communication, 2) Message queue for async processing, 3) Database for message persistence (Cassandra for scale), 4) Presence service, 5) Push notification service. Consider: message ordering, read receipts, group chats, offline messages.',
            'subcategory': 'system_design',
            'difficulty': 4,
            'tags': ['chat', 'websockets', 'real-time']
        },

        # Databases
        {
            'question': 'What is database normalization? Explain the normal forms.',
            'answer': '1NF: Atomic values, no repeating groups. 2NF: 1NF + no partial dependencies on composite key. 3NF: 2NF + no transitive dependencies. BCNF: Every determinant is a candidate key. Normalization reduces redundancy but may require more joins.',
            'subcategory': 'databases',
            'difficulty': 3,
            'tags': ['normalization', 'database-design', 'sql']
        },
        {
            'question': 'What is the difference between SQL and NoSQL databases? When would you use each?',
            'answer': 'SQL: Structured, ACID compliant, fixed schema, vertical scaling. Good for complex queries, transactions. NoSQL: Flexible schema, horizontal scaling, eventual consistency. Types: document (MongoDB), key-value (Redis), columnar (Cassandra), graph (Neo4j). Use NoSQL for scale, unstructured data, rapid development.',
            'subcategory': 'databases',
            'difficulty': 3,
            'tags': ['sql', 'nosql', 'database-comparison']
        },
        {
            'question': 'What is a database index? How does it improve query performance?',
            'answer': 'An index is a data structure (usually B-tree) that speeds up data retrieval. Like a book index - allows jumping to relevant pages. Trade-offs: faster reads, slower writes, additional storage. Types: clustered (one per table, reorders data), non-clustered (pointer to data).',
            'subcategory': 'databases',
            'difficulty': 3,
            'tags': ['indexing', 'query-optimization', 'b-tree']
        },
        {
            'question': 'Explain ACID properties in databases.',
            'answer': 'Atomicity: All or nothing transactions. Consistency: Database moves from valid state to valid state. Isolation: Concurrent transactions don\'t interfere. Durability: Committed transactions persist. Important for financial systems, critical data integrity.',
            'subcategory': 'databases',
            'difficulty': 3,
            'tags': ['acid', 'transactions', 'consistency']
        },
        {
            'question': 'What is database sharding? What are its challenges?',
            'answer': 'Sharding horizontally partitions data across multiple databases. Strategies: hash-based (even distribution), range-based (time/geography), directory-based. Challenges: cross-shard queries, rebalancing, consistency, increased complexity. Use when single database can\'t handle load.',
            'subcategory': 'databases',
            'difficulty': 4,
            'tags': ['sharding', 'scaling', 'distributed-databases']
        },

        # Concurrency
        {
            'question': 'What is a deadlock? How can you prevent it?',
            'answer': 'Deadlock: Two+ processes waiting for resources held by each other. Four conditions: mutual exclusion, hold and wait, no preemption, circular wait. Prevention: lock ordering, timeout, deadlock detection and recovery, avoid holding multiple locks.',
            'subcategory': 'concurrency',
            'difficulty': 4,
            'tags': ['deadlock', 'threading', 'synchronization']
        },
        {
            'question': 'What is the difference between a process and a thread?',
            'answer': 'Process: Independent execution unit with own memory space. Thread: Lightweight, shares memory within process. Threads have faster context switching, easier communication but risk race conditions. Processes are more isolated but have higher overhead.',
            'subcategory': 'concurrency',
            'difficulty': 2,
            'tags': ['processes', 'threads', 'fundamentals']
        },
        {
            'question': 'Explain the producer-consumer problem and how to solve it.',
            'answer': 'Producers add items to a bounded buffer; consumers remove them. Problems: buffer overflow/underflow, race conditions. Solutions: semaphores (counting for slots, binary for mutex), condition variables, blocking queues. Key: synchronize access, signal availability.',
            'subcategory': 'concurrency',
            'difficulty': 4,
            'tags': ['producer-consumer', 'synchronization', 'semaphores']
        },

        # Operating Systems
        {
            'question': 'What is virtual memory and why is it useful?',
            'answer': 'Virtual memory abstracts physical memory, giving each process isolated address space. Uses paging to swap data between RAM and disk. Benefits: process isolation, larger address space than physical RAM, memory protection, simplified memory management.',
            'subcategory': 'operating_systems',
            'difficulty': 3,
            'tags': ['virtual-memory', 'paging', 'memory-management']
        },
        {
            'question': 'Explain the difference between a mutex and a semaphore.',
            'answer': 'Mutex: Binary lock, only owner can unlock, provides mutual exclusion for critical sections. Semaphore: Counter-based, can be released by any thread, used for resource counting and signaling. Use mutex for locking; semaphore for resource pools and producer-consumer.',
            'subcategory': 'concurrency',
            'difficulty': 3,
            'tags': ['mutex', 'semaphore', 'synchronization']
        },

        # Networking
        {
            'question': 'Explain the TCP three-way handshake.',
            'answer': '1) Client sends SYN with sequence number. 2) Server responds with SYN-ACK, acknowledging client\'s sequence and sending its own. 3) Client sends ACK confirming server\'s sequence. Connection established. Ensures both sides ready and agree on sequence numbers.',
            'subcategory': 'networking',
            'difficulty': 3,
            'tags': ['tcp', 'networking', 'protocols']
        },
        {
            'question': 'What is the difference between TCP and UDP?',
            'answer': 'TCP: Connection-oriented, reliable delivery, ordered packets, flow control, congestion control. Higher overhead. UDP: Connectionless, no reliability guarantees, no ordering. Lower latency. Use TCP for web, email, file transfer. UDP for gaming, streaming, DNS.',
            'subcategory': 'networking',
            'difficulty': 2,
            'tags': ['tcp', 'udp', 'protocols']
        },
        {
            'question': 'What happens when you type a URL in the browser?',
            'answer': '1) DNS lookup for IP address. 2) TCP connection (3-way handshake). 3) TLS handshake if HTTPS. 4) HTTP request sent. 5) Server processes, returns response. 6) Browser parses HTML, requests CSS/JS/images. 7) Renders page, executes JavaScript.',
            'subcategory': 'networking',
            'difficulty': 3,
            'tags': ['dns', 'http', 'browser']
        },

        # Object-Oriented Design
        {
            'question': 'What are the SOLID principles?',
            'answer': 'S: Single Responsibility - one reason to change. O: Open/Closed - open for extension, closed for modification. L: Liskov Substitution - subtypes substitutable for base types. I: Interface Segregation - specific interfaces over general. D: Dependency Inversion - depend on abstractions.',
            'subcategory': 'oop',
            'difficulty': 3,
            'tags': ['solid', 'design-principles', 'oop']
        },
        {
            'question': 'What is the difference between composition and inheritance?',
            'answer': 'Inheritance: "is-a" relationship, subclass inherits from parent. Tight coupling. Composition: "has-a" relationship, object contains other objects. More flexible, easier to change. Favor composition: allows runtime behavior changes, avoids fragile base class problem.',
            'subcategory': 'oop',
            'difficulty': 3,
            'tags': ['composition', 'inheritance', 'design']
        },
        {
            'question': 'Explain the Factory design pattern and when to use it.',
            'answer': 'Factory creates objects without specifying exact class. Client calls factory method instead of constructor. Use when: creation logic is complex, need to decouple client from concrete classes, want to centralize object creation. Variations: Simple Factory, Factory Method, Abstract Factory.',
            'subcategory': 'oop',
            'difficulty': 3,
            'tags': ['design-patterns', 'factory', 'creational']
        },
    ]

    # LeetCode-style coding problems organized by pattern
    LEETCODE_PROBLEMS = [
        # Two Pointers
        {
            'question': 'Given a sorted array, find two numbers that sum to a target. Return their indices.',
            'answer': 'Use two pointers at start and end. If sum < target, move left pointer right. If sum > target, move right pointer left. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['two-pointers', 'arrays', 'easy'],
            'company': 'Google'
        },
        {
            'question': 'Given a string, determine if it is a palindrome, considering only alphanumeric characters.',
            'answer': 'Two pointers from start and end. Skip non-alphanumeric. Compare lowercase characters. Move pointers inward until they meet. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['two-pointers', 'strings', 'easy'],
            'company': 'Facebook'
        },
        {
            'question': 'Remove duplicates from a sorted array in-place and return the new length.',
            'answer': 'Use two pointers: slow for position to write, fast to scan. When fast finds new value, write to slow position. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['two-pointers', 'arrays', 'easy'],
            'company': 'Microsoft'
        },

        # Sliding Window
        {
            'question': 'Find the maximum sum subarray of size k.',
            'answer': 'Sliding window: compute sum of first k elements. Slide window by subtracting leftmost, adding next element. Track maximum. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['sliding-window', 'arrays', 'easy'],
            'company': 'Amazon'
        },
        {
            'question': 'Find the longest substring without repeating characters.',
            'answer': 'Sliding window with hash set. Expand right, if duplicate shrink left until no duplicate. Track max length. O(n) time, O(min(n,alphabet)) space.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['sliding-window', 'strings', 'hash-set', 'medium'],
            'company': 'Amazon'
        },
        {
            'question': 'Find the minimum window substring containing all characters of another string.',
            'answer': 'Sliding window with character frequency maps. Expand right to include all chars, shrink left to minimize. Track minimum valid window. O(n+m) time.',
            'subcategory': 'algorithms',
            'difficulty': 5,
            'tags': ['sliding-window', 'strings', 'hash-map', 'hard'],
            'company': 'Facebook'
        },

        # Binary Search
        {
            'question': 'Search for a target in a rotated sorted array.',
            'answer': 'Binary search: determine which half is sorted, check if target in sorted half, adjust bounds accordingly. O(log n) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['binary-search', 'arrays', 'medium'],
            'company': 'Facebook'
        },
        {
            'question': 'Find the first and last position of a target in a sorted array.',
            'answer': 'Two binary searches: one to find leftmost (continue left when equal), one for rightmost (continue right when equal). O(log n) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['binary-search', 'arrays', 'medium'],
            'company': 'LinkedIn'
        },

        # Trees
        {
            'question': 'Invert a binary tree (mirror it).',
            'answer': 'Recursively swap left and right children for each node. Base case: null node. DFS approach. O(n) time, O(h) space for recursion.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['trees', 'recursion', 'easy'],
            'company': 'Google'
        },
        {
            'question': 'Validate if a binary tree is a valid BST.',
            'answer': 'Recursively check each node against min/max bounds. Left child: upper bound = parent. Right child: lower bound = parent. O(n) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['trees', 'bst', 'recursion', 'medium'],
            'company': 'Amazon'
        },
        {
            'question': 'Find the lowest common ancestor of two nodes in a binary tree.',
            'answer': 'Recursive: if current is either node, return it. Recurse left and right. If both return non-null, current is LCA. Otherwise return the non-null result. O(n) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['trees', 'recursion', 'medium'],
            'company': 'Facebook'
        },

        # Dynamic Programming
        {
            'question': 'Climb stairs: you can climb 1 or 2 steps. How many distinct ways to reach step n?',
            'answer': 'DP: ways[i] = ways[i-1] + ways[i-2]. Same as Fibonacci. Base: ways[1]=1, ways[2]=2. O(n) time, O(1) space with just two variables.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['dynamic-programming', 'easy'],
            'company': 'Amazon'
        },
        {
            'question': 'Longest increasing subsequence in an array.',
            'answer': 'DP: dp[i] = max length ending at i. For each i, check all j < i where nums[j] < nums[i]. O(n²). Can optimize to O(n log n) with binary search.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['dynamic-programming', 'medium'],
            'company': 'Microsoft'
        },
        {
            'question': 'Coin change: find minimum coins needed to make amount.',
            'answer': 'DP: dp[i] = min coins for amount i. For each amount, try each coin if coin <= amount, dp[i] = min(dp[i], dp[i-coin]+1). O(amount * coins) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['dynamic-programming', 'medium'],
            'company': 'Google'
        },
        {
            'question': 'Edit distance: minimum operations to convert one string to another.',
            'answer': 'DP: dp[i][j] = min ops for first i chars of s1 to first j chars of s2. If chars equal, dp[i][j] = dp[i-1][j-1]. Else min of insert/delete/replace + 1. O(mn) time/space.',
            'subcategory': 'algorithms',
            'difficulty': 4,
            'tags': ['dynamic-programming', 'strings', 'hard'],
            'company': 'Google'
        },

        # Graphs
        {
            'question': 'Number of islands: count connected components in a 2D grid.',
            'answer': 'DFS/BFS from each unvisited land cell. Mark visited cells. Count number of DFS/BFS calls initiated. O(mn) time and space.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['graphs', 'dfs', 'bfs', 'medium'],
            'company': 'Amazon'
        },
        {
            'question': 'Clone a graph: create a deep copy of an undirected graph.',
            'answer': 'BFS/DFS with hash map tracking cloned nodes. For each node, clone if not seen, then connect to cloned neighbors. O(V+E) time and space.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['graphs', 'bfs', 'hash-map', 'medium'],
            'company': 'Facebook'
        },
        {
            'question': 'Course schedule: can you finish all courses given prerequisites?',
            'answer': 'Topological sort / cycle detection. Build adjacency list. DFS with three states (unvisited, visiting, visited). If back edge to visiting node, cycle exists. O(V+E) time.',
            'subcategory': 'algorithms',
            'difficulty': 3,
            'tags': ['graphs', 'topological-sort', 'dfs', 'medium'],
            'company': 'Amazon'
        },

        # Linked Lists
        {
            'question': 'Reverse a singly linked list.',
            'answer': 'Iterative: maintain prev, curr, next pointers. Update curr.next = prev, move all pointers forward. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['linked-lists', 'easy'],
            'company': 'Microsoft'
        },
        {
            'question': 'Merge two sorted linked lists.',
            'answer': 'Use dummy head. Compare heads, append smaller to result, advance that pointer. When one exhausted, append other. O(n+m) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['linked-lists', 'easy'],
            'company': 'Amazon'
        },
        {
            'question': 'Find the middle of a linked list.',
            'answer': 'Two pointers: slow moves 1 step, fast moves 2 steps. When fast reaches end, slow is at middle. O(n) time, O(1) space.',
            'subcategory': 'algorithms',
            'difficulty': 2,
            'tags': ['linked-lists', 'two-pointers', 'easy'],
            'company': 'Amazon'
        },
    ]

    # Company-specific questions
    COMPANY_QUESTIONS = {
        'google': [
            {
                'question': 'Design a web crawler that can handle billions of pages.',
                'answer': 'Components: URL frontier (priority queue), fetcher workers, content parser, deduplication (bloom filter for URLs, SimHash for content), distributed coordination. Consider politeness (robots.txt, rate limiting), freshness policy, handling dynamic content.',
                'subcategory': 'system_design',
                'difficulty': 5,
                'tags': ['web-crawler', 'distributed-systems', 'google']
            },
            {
                'question': 'Design Google Autocomplete (typeahead suggestions).',
                'answer': 'Trie data structure for prefix matching. Rank by frequency/recency. Serve from distributed cache (Memcached). Background job updates trie from search logs. Consider personalization, trending queries, offensive content filtering.',
                'subcategory': 'system_design',
                'difficulty': 4,
                'tags': ['autocomplete', 'trie', 'google']
            },
        ],
        'amazon': [
            {
                'question': 'Design an e-commerce product recommendation system.',
                'answer': 'Collaborative filtering (user-item matrix), content-based filtering (item features), hybrid approach. Real-time personalization. A/B testing framework. Data pipeline for training. Consider cold start problem, diversity, explain recommendations.',
                'subcategory': 'system_design',
                'difficulty': 4,
                'tags': ['recommendations', 'machine-learning', 'amazon']
            },
            {
                'question': 'Design a flash sale system that handles millions of concurrent users.',
                'answer': 'Pre-warm inventory in cache. Rate limiting per user. Queue-based order processing. Optimistic locking for inventory. CDN for static content. Database sharding. Circuit breakers. Consider fairness, preventing bots.',
                'subcategory': 'system_design',
                'difficulty': 5,
                'tags': ['flash-sale', 'high-availability', 'amazon']
            },
        ],
        'meta': [
            {
                'question': 'Design Facebook News Feed.',
                'answer': 'Fan-out on write (push) vs fan-out on read (pull). Hybrid: push for active users, pull for celebrity posts. Ranking service (ML model). Content cache. Aggregation service. Consider freshness, diversity, engagement optimization.',
                'subcategory': 'system_design',
                'difficulty': 5,
                'tags': ['news-feed', 'feed-ranking', 'meta']
            },
            {
                'question': 'Design Facebook Messenger.',
                'answer': 'WebSocket for real-time. Message queue (Kafka) for reliability. Cassandra for messages (write-heavy). Presence service. Push notifications. E2E encryption. Group chat fan-out. Offline message sync.',
                'subcategory': 'system_design',
                'difficulty': 5,
                'tags': ['messenger', 'real-time', 'meta']
            },
        ],
        'microsoft': [
            {
                'question': 'Design a collaborative document editor like Google Docs.',
                'answer': 'Operational Transformation (OT) or CRDT for conflict resolution. WebSocket for real-time sync. Versioning and history. Presence awareness. Offline support with sync. Consider cursor positions, comments, formatting.',
                'subcategory': 'system_design',
                'difficulty': 5,
                'tags': ['collaborative-editing', 'crdt', 'microsoft']
            },
        ],
    }

    def __init__(self):
        self.questions = []

    async def load_all(self) -> list[TechnicalQuestion]:
        """Load all technical interview questions"""
        all_questions = []

        # Load curated software engineering questions
        all_questions.extend(self._load_software_engineering())

        # Load LeetCode-style problems
        all_questions.extend(self._load_leetcode_problems())

        # Load company-specific questions
        all_questions.extend(self._load_company_questions())

        print(f"[TechnicalLoader] Loaded {len(all_questions)} technical questions")
        return all_questions

    def _load_software_engineering(self) -> list[TechnicalQuestion]:
        """Load curated software engineering questions"""
        questions = []
        for q in self.SOFTWARE_ENGINEERING_QUESTIONS:
            questions.append(TechnicalQuestion(
                question_text=q['question'],
                answer_text=q.get('answer'),
                category='technical',
                subcategory=q.get('subcategory'),
                difficulty=q.get('difficulty', 3),
                tags=q.get('tags', []),
                source='curated:software_engineering'
            ))
        return questions

    def _load_leetcode_problems(self) -> list[TechnicalQuestion]:
        """Load LeetCode-style coding problems"""
        questions = []
        for q in self.LEETCODE_PROBLEMS:
            questions.append(TechnicalQuestion(
                question_text=q['question'],
                answer_text=q.get('answer'),
                category='technical',
                subcategory=q.get('subcategory', 'algorithms'),
                difficulty=q.get('difficulty', 3),
                company=q.get('company'),
                tags=q.get('tags', []),
                source='curated:leetcode_style'
            ))
        return questions

    def _load_company_questions(self) -> list[TechnicalQuestion]:
        """Load company-specific questions"""
        questions = []
        for company, company_questions in self.COMPANY_QUESTIONS.items():
            for q in company_questions:
                questions.append(TechnicalQuestion(
                    question_text=q['question'],
                    answer_text=q.get('answer'),
                    category='technical',
                    subcategory=q.get('subcategory'),
                    difficulty=q.get('difficulty', 4),
                    company=company,
                    tags=q.get('tags', []),
                    source=f'curated:company:{company}'
                ))
        return questions


# Test
if __name__ == "__main__":
    async def test():
        loader = TechnicalInterviewLoader()
        questions = await loader.load_all()
        print(f"\nLoaded {len(questions)} questions")

        # Sample by subcategory
        subcats = {}
        for q in questions:
            subcat = q.subcategory or 'general'
            subcats[subcat] = subcats.get(subcat, 0) + 1

        print("\nBy subcategory:")
        for subcat, count in sorted(subcats.items()):
            print(f"  {subcat}: {count}")

    asyncio.run(test())
