"""
Tech Interview Handbook Content Loader
Parses markdown files from tech-interview-handbook and inserts into database
"""

import os
import re
import json
import asyncio
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field
import asyncpg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Path to the handbook
HANDBOOK_PATH = Path(__file__).parent.parent.parent / "tech-interview-handbook-master"


@dataclass
class KnowledgeArticle:
    """Parsed knowledge article from handbook"""
    slug: str
    title: str
    knowledge_type: str
    summary: str
    content: str
    key_points: list = field(default_factory=list)
    examples: list = field(default_factory=list)
    applies_to: list = field(default_factory=list)
    job_roles: list = field(default_factory=list)
    source: str = "tech-interview-handbook"
    source_url: str = ""


@dataclass
class ScoringCriterion:
    """Parsed scoring criterion"""
    slug: str
    category: str
    criterion_name: str
    description: str
    positive_signals: list = field(default_factory=list)
    negative_signals: list = field(default_factory=list)
    question_types: list = field(default_factory=list)


@dataclass
class StarExample:
    """Parsed STAR format example"""
    question_text: str
    situation: str
    task: str
    action: str
    result: str
    qualities_demonstrated: list = field(default_factory=list)
    job_role: Optional[str] = None
    source: str = "tech-interview-handbook"


@dataclass
class CompanyTips:
    """Parsed company-specific interview tips"""
    company_name: str
    company_slug: str
    common_questions: list = field(default_factory=list)
    culture_tips: list = field(default_factory=list)
    source: str = "tech-interview-handbook"
    source_url: str = ""


class HandbookMarkdownParser:
    """Parses markdown files from the handbook"""

    def parse_frontmatter(self, content: str) -> tuple[dict, str]:
        """Extract YAML frontmatter and return (metadata, content)"""
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                frontmatter = parts[1].strip()
                metadata = {}
                for line in frontmatter.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        metadata[key.strip()] = value.strip()
                return metadata, parts[2].strip()
        return {}, content

    def extract_summary(self, content: str, max_length: int = 300) -> str:
        """Extract first paragraph as summary"""
        # Remove markdown headers and find first paragraph
        lines = content.split('\n\n')
        for para in lines:
            para = para.strip()
            if para and not para.startswith('#') and not para.startswith('|'):
                # Clean markdown formatting
                summary = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', para)  # Links
                summary = re.sub(r'\*\*([^*]+)\*\*', r'\1', summary)  # Bold
                summary = re.sub(r'\*([^*]+)\*', r'\1', summary)  # Italic
                summary = summary.replace('>', '').strip()
                if len(summary) > max_length:
                    summary = summary[:max_length-3] + "..."
                return summary
        return ""

    def extract_bullet_points(self, content: str) -> list:
        """Extract bullet points as key points"""
        points = []
        for line in content.split('\n'):
            line = line.strip()
            if line.startswith('- ') or line.startswith('* '):
                point = line[2:].strip()
                # Clean markdown
                point = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', point)
                point = re.sub(r'\*\*([^*]+)\*\*', r'\1', point)
                if point and len(point) > 10:
                    points.append(point)
        return points[:20]  # Limit to 20

    def extract_examples(self, content: str) -> list:
        """Extract example blocks (> quoted sections)"""
        examples = []
        current_example = []
        in_example = False

        for line in content.split('\n'):
            if line.strip().startswith('>'):
                in_example = True
                current_example.append(line.strip()[1:].strip())
            elif in_example and line.strip() == '':
                if current_example:
                    example_text = ' '.join(current_example)
                    if len(example_text) > 50:  # Skip very short ones
                        examples.append(example_text)
                    current_example = []
                    in_example = False

        if current_example:
            example_text = ' '.join(current_example)
            if len(example_text) > 50:
                examples.append(example_text)

        return examples[:10]  # Limit to 10

    def extract_table_data(self, content: str) -> list[dict]:
        """Extract data from markdown tables"""
        tables = []
        lines = content.split('\n')
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('|') and '|' in line[1:]:
                # Found table header
                headers = [h.strip() for h in line.split('|')[1:-1]]
                i += 1
                # Skip separator row
                if i < len(lines) and '---' in lines[i]:
                    i += 1
                # Parse data rows
                table_rows = []
                while i < len(lines) and lines[i].strip().startswith('|'):
                    values = [v.strip() for v in lines[i].split('|')[1:-1]]
                    if len(values) == len(headers):
                        table_rows.append(dict(zip(headers, values)))
                    i += 1
                if table_rows:
                    tables.append(table_rows)
            else:
                i += 1
        return tables


class HandbookContentLoader:
    """Loads and processes all handbook content"""

    # Map files to knowledge types
    FILE_TYPE_MAP = {
        'star-format.md': 'framework',
        'behavioral-questions.md': 'preparation',
        'coding-signals.md': 'evaluation',
        'interviewer-cheatsheet.md': 'best_practice',
        'self-introduction.md': 'technique',
        'psychological-tricks.md': 'technique',
        'during-coding-interview.md': 'structure',
        'behavioral-round-overview.md': 'structure',
        'coding-round-overview.md': 'structure',
        'cheatsheet.md': 'preparation',
        'mock-interviews.md': 'preparation',
        'questions-to-ask.md': 'technique',
        'interview-formats.md': 'structure',
    }

    # Which question types each file applies to
    FILE_APPLIES_TO = {
        'star-format.md': ['behavioral'],
        'behavioral-questions.md': ['behavioral'],
        'coding-signals.md': ['technical'],
        'interviewer-cheatsheet.md': ['interviewer'],
        'self-introduction.md': ['candidate'],
        'psychological-tricks.md': ['candidate'],
        'during-coding-interview.md': ['technical', 'candidate'],
        'coding-round-overview.md': ['technical'],
        'behavioral-round-overview.md': ['behavioral'],
    }

    def __init__(self, handbook_path: Path = None):
        self.handbook_path = handbook_path or HANDBOOK_PATH
        self.parser = HandbookMarkdownParser()
        self.articles: list[KnowledgeArticle] = []
        self.scoring_criteria: list[ScoringCriterion] = []
        self.star_examples: list[StarExample] = []
        self.company_tips: list[CompanyTips] = []

    def load_all(self):
        """Load all content from handbook"""
        print("\n" + "=" * 60)
        print("LOADING TECH INTERVIEW HANDBOOK CONTENT")
        print("=" * 60)

        contents_path = self.handbook_path / "contents"

        if not contents_path.exists():
            print(f"[ERROR] Contents path not found: {contents_path}")
            return

        # Load main content files
        self._load_content_files(contents_path)

        # Parse coding-signals.md specifically for scoring criteria
        self._load_coding_signals(contents_path / "coding-signals.md")

        # Parse star-format.md for STAR example
        self._load_star_examples(contents_path / "star-format.md")

        # Parse behavioral-questions.md for company tips
        self._load_company_questions(contents_path / "behavioral-questions.md")

        print(f"\n[DONE] Loaded:")
        print(f"  - {len(self.articles)} knowledge articles")
        print(f"  - {len(self.scoring_criteria)} scoring criteria")
        print(f"  - {len(self.star_examples)} STAR examples")
        print(f"  - {len(self.company_tips)} company tip sets")

    def _load_content_files(self, contents_path: Path):
        """Load markdown files as knowledge articles"""
        for filename, knowledge_type in self.FILE_TYPE_MAP.items():
            filepath = contents_path / filename
            if filepath.exists():
                article = self._parse_article(filepath, knowledge_type)
                if article:
                    self.articles.append(article)
                    print(f"  [OK] {filename} -> {knowledge_type}")
            else:
                print(f"  [SKIP] {filename} not found")

    def _parse_article(self, filepath: Path, knowledge_type: str) -> Optional[KnowledgeArticle]:
        """Parse a single markdown file into a KnowledgeArticle"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            metadata, body = self.parser.parse_frontmatter(content)

            slug = metadata.get('id', filepath.stem)
            title = metadata.get('title', filepath.stem.replace('-', ' ').title())

            summary = self.parser.extract_summary(body)
            key_points = self.parser.extract_bullet_points(body)
            examples = self.parser.extract_examples(body)

            applies_to = self.FILE_APPLIES_TO.get(filepath.name, [])

            return KnowledgeArticle(
                slug=slug,
                title=title,
                knowledge_type=knowledge_type,
                summary=summary,
                content=body,
                key_points=key_points,
                examples=examples,
                applies_to=applies_to,
                source="tech-interview-handbook",
                source_url=f"https://github.com/yangshun/tech-interview-handbook/blob/main/contents/{filepath.name}"
            )
        except Exception as e:
            print(f"  [ERROR] Failed to parse {filepath}: {e}")
            return None

    def _load_coding_signals(self, filepath: Path):
        """Parse coding-signals.md into scoring criteria"""
        if not filepath.exists():
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            _, body = self.parser.parse_frontmatter(content)

            # Parse the structured sections
            current_category = None
            current_criterion = None
            positive = []
            negative = []

            for line in body.split('\n'):
                line = line.strip()

                # Category headers like ## Communication
                if line.startswith('## '):
                    if current_criterion and current_category:
                        self.scoring_criteria.append(ScoringCriterion(
                            slug=f"{current_category.lower().replace(' ', '_')}_{current_criterion.lower().replace(' ', '_')}",
                            category=self._normalize_category(current_category),
                            criterion_name=current_criterion,
                            description=current_criterion,
                            positive_signals=positive,
                            negative_signals=negative,
                            question_types=['technical']
                        ))
                    current_category = line[3:].strip()
                    current_criterion = None
                    positive = []
                    negative = []

                # Sub-headers like ### Clarify problem
                elif line.startswith('### '):
                    if current_criterion and current_category:
                        self.scoring_criteria.append(ScoringCriterion(
                            slug=f"{current_category.lower().replace(' ', '_')}_{current_criterion.lower().replace(' ', '_')}",
                            category=self._normalize_category(current_category),
                            criterion_name=current_criterion,
                            description=current_criterion,
                            positive_signals=positive,
                            negative_signals=negative,
                            question_types=['technical']
                        ))
                    current_criterion = line[4:].strip()
                    positive = []
                    negative = []

                # Positive signal
                elif line.startswith('- 👍'):
                    signal = line.replace('- 👍', '').strip()
                    positive.append(signal)

                # Negative signal
                elif line.startswith('- 👎'):
                    signal = line.replace('- 👎', '').strip()
                    negative.append(signal)

            # Don't forget the last one
            if current_criterion and current_category:
                self.scoring_criteria.append(ScoringCriterion(
                    slug=f"{current_category.lower().replace(' ', '_')}_{current_criterion.lower().replace(' ', '_')}",
                    category=self._normalize_category(current_category),
                    criterion_name=current_criterion,
                    description=current_criterion,
                    positive_signals=positive,
                    negative_signals=negative,
                    question_types=['technical']
                ))

            print(f"  [OK] Extracted {len(self.scoring_criteria)} scoring criteria from coding-signals.md")

        except Exception as e:
            print(f"  [ERROR] Failed to parse coding signals: {e}")

    def _normalize_category(self, cat: str) -> str:
        """Normalize category name to database enum"""
        cat_lower = cat.lower()
        if 'communication' in cat_lower:
            return 'communication'
        elif 'problem' in cat_lower:
            return 'problem_solving'
        elif 'technical' in cat_lower:
            return 'technical_competency'
        elif 'testing' in cat_lower:
            return 'testing'
        elif 'behavioral' in cat_lower:
            return 'behavioral'
        return 'technical_competency'

    def _load_star_examples(self, filepath: Path):
        """Parse star-format.md for STAR examples"""
        if not filepath.exists():
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            _, body = self.parser.parse_frontmatter(content)

            # Find the example section
            if '## Example' in body:
                example_section = body.split('## Example')[1]

                # Extract the question
                question_match = re.search(r'\*\*"([^"]+)"\*\*', example_section)
                question = question_match.group(1) if question_match else "Tell me about a conflict situation"

                # Extract STAR components
                situation = self._extract_section(example_section, '### Situation', '### Task')
                task = self._extract_section(example_section, '### Task', '### Action')
                action = self._extract_section(example_section, '### Action', '### Result')
                result = self._extract_section(example_section, '### Result', '### Qualities')

                # Extract qualities
                qualities = []
                if '### Qualities' in example_section:
                    qualities_section = example_section.split('### Qualities')[1]
                    for line in qualities_section.split('\n'):
                        if line.strip().startswith('- **'):
                            quality = re.search(r'\*\*([^*]+)\*\*', line)
                            if quality:
                                qualities.append(quality.group(1).lower().replace(' ', '_'))

                if situation and task and action and result:
                    self.star_examples.append(StarExample(
                        question_text=question,
                        situation=situation,
                        task=task,
                        action=action,
                        result=result,
                        qualities_demonstrated=qualities,
                        source="tech-interview-handbook"
                    ))
                    print(f"  [OK] Extracted STAR example from star-format.md")

        except Exception as e:
            print(f"  [ERROR] Failed to parse STAR examples: {e}")

    def _extract_section(self, content: str, start_marker: str, end_marker: str) -> str:
        """Extract content between two markers"""
        if start_marker not in content:
            return ""
        section = content.split(start_marker)[1]
        if end_marker and end_marker in section:
            section = section.split(end_marker)[0]
        # Clean up quoted text
        lines = []
        for line in section.strip().split('\n'):
            line = line.strip()
            if line.startswith('>'):
                lines.append(line[1:].strip())
        return ' '.join(lines)

    def _load_company_questions(self, filepath: Path):
        """Parse behavioral-questions.md for company-specific tips"""
        if not filepath.exists():
            return

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            _, body = self.parser.parse_frontmatter(content)

            # Find company sections (## Company Name)
            companies = ['Airbnb', 'Amazon', 'ByteDance', 'Dropbox', 'Lyft', 'Palantir', 'Slack', 'Stack Overflow', 'Stripe', 'Twitter']

            for company in companies:
                if f'## {company}' in body:
                    section_start = body.index(f'## {company}')
                    # Find next section
                    next_section = len(body)
                    for other in companies:
                        if other != company and f'## {other}' in body:
                            idx = body.index(f'## {other}')
                            if idx > section_start and idx < next_section:
                                next_section = idx

                    section = body[section_start:next_section]

                    # Extract questions
                    questions = []
                    for line in section.split('\n'):
                        line = line.strip()
                        if line.startswith('- '):
                            q = line[2:].strip()
                            if q and '?' in q or q.startswith('**'):
                                # Clean formatting
                                q = re.sub(r'\*\*([^*]+)\*\*', r'\1', q)
                                questions.append(q)

                    if questions:
                        self.company_tips.append(CompanyTips(
                            company_name=company,
                            company_slug=company.lower().replace(' ', '_'),
                            common_questions=questions,
                            source="tech-interview-handbook"
                        ))

            print(f"  [OK] Extracted {len(self.company_tips)} company question sets")

        except Exception as e:
            print(f"  [ERROR] Failed to parse company questions: {e}")


class HandbookDatabaseInserter:
    """Inserts handbook content into database"""

    def __init__(self, database_url: str = None):
        self.database_url = database_url or DATABASE_URL
        self.pool = None

    async def connect(self):
        """Create connection pool"""
        self.pool = await asyncpg.create_pool(self.database_url)
        print("[DB] Connected for handbook insertion")

    async def close(self):
        """Close connection pool"""
        if self.pool:
            await self.pool.close()

    async def insert_articles(self, articles: list[KnowledgeArticle]) -> dict:
        """Insert knowledge articles"""
        stats = {'inserted': 0, 'updated': 0, 'errors': 0}

        for article in articles:
            try:
                async with self.pool.acquire() as conn:
                    result = await conn.execute("""
                        INSERT INTO interview_knowledge (
                            slug, title, knowledge_type, summary, content,
                            key_points, examples, applies_to, job_roles,
                            source, source_url
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                        ON CONFLICT (slug) DO UPDATE SET
                            title = EXCLUDED.title,
                            knowledge_type = EXCLUDED.knowledge_type,
                            summary = EXCLUDED.summary,
                            content = EXCLUDED.content,
                            key_points = EXCLUDED.key_points,
                            examples = EXCLUDED.examples,
                            applies_to = EXCLUDED.applies_to,
                            source = EXCLUDED.source,
                            source_url = EXCLUDED.source_url,
                            updated_at = NOW()
                    """,
                        article.slug,
                        article.title,
                        article.knowledge_type,
                        article.summary,
                        article.content,
                        json.dumps(article.key_points),
                        json.dumps(article.examples),
                        article.applies_to,
                        article.job_roles,
                        article.source,
                        article.source_url
                    )
                    if 'INSERT' in result:
                        stats['inserted'] += 1
                    else:
                        stats['updated'] += 1
            except Exception as e:
                print(f"  [ERROR] Failed to insert article {article.slug}: {e}")
                stats['errors'] += 1

        return stats

    async def insert_scoring_criteria(self, criteria: list[ScoringCriterion]) -> dict:
        """Insert scoring criteria"""
        stats = {'inserted': 0, 'updated': 0, 'errors': 0}

        for criterion in criteria:
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO scoring_criteria (
                            slug, category, criterion_name, description,
                            positive_signals, negative_signals, question_types
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7)
                        ON CONFLICT (slug) DO UPDATE SET
                            category = EXCLUDED.category,
                            criterion_name = EXCLUDED.criterion_name,
                            description = EXCLUDED.description,
                            positive_signals = EXCLUDED.positive_signals,
                            negative_signals = EXCLUDED.negative_signals,
                            question_types = EXCLUDED.question_types,
                            updated_at = NOW()
                    """,
                        criterion.slug,
                        criterion.category,
                        criterion.criterion_name,
                        criterion.description,
                        json.dumps(criterion.positive_signals),
                        json.dumps(criterion.negative_signals),
                        criterion.question_types
                    )
                    stats['inserted'] += 1
            except Exception as e:
                print(f"  [ERROR] Failed to insert criterion {criterion.slug}: {e}")
                stats['errors'] += 1

        return stats

    async def insert_star_examples(self, examples: list[StarExample]) -> dict:
        """Insert STAR examples"""
        stats = {'inserted': 0, 'errors': 0}

        for example in examples:
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO star_examples (
                            question_text, situation, task, action, result,
                            qualities_demonstrated, job_role, source
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """,
                        example.question_text,
                        example.situation,
                        example.task,
                        example.action,
                        example.result,
                        example.qualities_demonstrated,
                        example.job_role,
                        example.source
                    )
                    stats['inserted'] += 1
            except Exception as e:
                print(f"  [ERROR] Failed to insert STAR example: {e}")
                stats['errors'] += 1

        return stats

    async def insert_company_tips(self, tips: list[CompanyTips]) -> dict:
        """Insert company interview tips"""
        stats = {'inserted': 0, 'updated': 0, 'errors': 0}

        for tip in tips:
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute("""
                        INSERT INTO company_interview_tips (
                            company_name, company_slug, common_questions,
                            culture_tips, source, source_url
                        ) VALUES ($1, $2, $3, $4, $5, $6)
                        ON CONFLICT (company_slug) DO UPDATE SET
                            company_name = EXCLUDED.company_name,
                            common_questions = EXCLUDED.common_questions,
                            culture_tips = EXCLUDED.culture_tips,
                            source = EXCLUDED.source,
                            updated_at = NOW()
                    """,
                        tip.company_name,
                        tip.company_slug,
                        json.dumps(tip.common_questions),
                        tip.culture_tips,
                        tip.source,
                        tip.source_url
                    )
                    stats['inserted'] += 1
            except Exception as e:
                print(f"  [ERROR] Failed to insert company tips {tip.company_slug}: {e}")
                stats['errors'] += 1

        return stats

    async def get_stats(self) -> dict:
        """Get database statistics"""
        async with self.pool.acquire() as conn:
            knowledge_count = await conn.fetchval("SELECT COUNT(*) FROM interview_knowledge")
            criteria_count = await conn.fetchval("SELECT COUNT(*) FROM scoring_criteria")
            star_count = await conn.fetchval("SELECT COUNT(*) FROM star_examples")
            company_count = await conn.fetchval("SELECT COUNT(*) FROM company_interview_tips")

            knowledge_by_type = await conn.fetch("""
                SELECT knowledge_type, COUNT(*) as count
                FROM interview_knowledge
                GROUP BY knowledge_type
                ORDER BY count DESC
            """)

        return {
            'knowledge_articles': knowledge_count,
            'scoring_criteria': criteria_count,
            'star_examples': star_count,
            'company_tips': company_count,
            'by_type': {row['knowledge_type']: row['count'] for row in knowledge_by_type}
        }


async def run_handbook_loader():
    """Main entry point to load handbook content"""
    print("\n" + "#" * 60)
    print("#  TECH INTERVIEW HANDBOOK CONTENT LOADER")
    print("#" * 60)

    # Load content from files
    loader = HandbookContentLoader()
    loader.load_all()

    # Insert into database
    inserter = HandbookDatabaseInserter()
    await inserter.connect()

    print("\n" + "=" * 60)
    print("INSERTING INTO DATABASE")
    print("=" * 60)

    # Insert articles
    article_stats = await inserter.insert_articles(loader.articles)
    print(f"  Knowledge articles: {article_stats['inserted']} inserted, {article_stats['errors']} errors")

    # Insert scoring criteria
    criteria_stats = await inserter.insert_scoring_criteria(loader.scoring_criteria)
    print(f"  Scoring criteria: {criteria_stats['inserted']} inserted, {criteria_stats['errors']} errors")

    # Insert STAR examples
    star_stats = await inserter.insert_star_examples(loader.star_examples)
    print(f"  STAR examples: {star_stats['inserted']} inserted, {star_stats['errors']} errors")

    # Insert company tips
    company_stats = await inserter.insert_company_tips(loader.company_tips)
    print(f"  Company tips: {company_stats['inserted']} inserted, {company_stats['errors']} errors")

    # Get final stats
    db_stats = await inserter.get_stats()

    print("\n" + "=" * 60)
    print("DATABASE TOTALS")
    print("=" * 60)
    print(f"  Knowledge articles: {db_stats['knowledge_articles']}")
    print(f"  Scoring criteria: {db_stats['scoring_criteria']}")
    print(f"  STAR examples: {db_stats['star_examples']}")
    print(f"  Company tips: {db_stats['company_tips']}")
    print(f"\n  By knowledge type: {db_stats['by_type']}")

    await inserter.close()

    return db_stats


if __name__ == "__main__":
    asyncio.run(run_handbook_loader())
