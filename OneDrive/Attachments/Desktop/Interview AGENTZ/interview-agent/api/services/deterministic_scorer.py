"""
Deterministic Scoring Layer
Rule-based scoring checks that run before LLM evaluation
Fast, consistent, and transparent
"""

import re
from typing import Optional
from dataclasses import dataclass, field

from ..models.scoring import (
    DeterministicFeatures,
    QuestionType,
    ScoringDimension,
)


# ============================================================================
# PATTERNS AND KEYWORDS
# ============================================================================

STAR_PATTERNS = {
    'situation': [
        r'\b(situation|context|background|scenario|at that time|when i was|working on)\b',
        r'\b(faced with|dealing with|confronted|encountered)\b',
    ],
    'task': [
        r'\b(task|challenge|goal|objective|responsibility|needed to|had to|my role was)\b',
        r'\b(assigned|expected|required|charged with)\b',
    ],
    'action': [
        r'\b(i did|i decided|i took|i implemented|i created|i built|i led)\b',
        r'\b(my approach|i started|i began|i initiated|i drove)\b',
        r'\b(steps i took|actions i|i personally)\b',
    ],
    'result': [
        r'\b(result|outcome|impact|achieved|delivered|led to|resulted in)\b',
        r'\b(success|improvement|increase|decrease|reduction|growth)\b',
        r'\b(as a result|in the end|ultimately|finally)\b',
    ],
}

QUANTIFIED_IMPACT_PATTERNS = [
    r'\b\d+%\b',                           # Percentages: 15%, 200%
    r'\$[\d,]+(?:k|m|b)?\b',               # Dollar amounts: $1M, $500k
    r'\b\d+x\b',                           # Multipliers: 3x, 10x
    r'\b\d+(?:ms|s|min|hr|hours|days|weeks|months)\b',  # Time: 100ms, 2 weeks
    r'\bfrom \d+ to \d+\b',                # Ranges: from 5 to 50
    r'\breduced by \d+\b',                 # Reductions
    r'\bincreased by \d+\b',               # Increases
    r'\b\d+ users?\b',                     # User counts
    r'\b\d+ (customers?|clients?|requests?|transactions?)\b',
]

TRADEOFF_PATTERNS = [
    r'\btradeoff\b',
    r'\btrade-off\b',
    r'\bpros and cons\b',
    r'\bon the other hand\b',
    r'\bweighed (the )?options?\b',
    r'\balternatively\b',
    r'\bcould have (also )?done\b',
    r'\binstead of\b',
    r'\bcompared to\b',
    r'\bconsidering (the )?alternatives?\b',
    r'\bdownside (is|was|would be)\b',
    r'\bupside (is|was|would be)\b',
]

EDGE_CASE_PATTERNS = [
    r'\bedge case\b',
    r'\bcorner case\b',
    r'\bwhat if\b',
    r'\bin case of\b',
    r'\bexception\b',
    r'\berror handling\b',
    r'\bfailure scenario\b',
    r'\brollback\b',
    r'\bfallback\b',
    r'\bgraceful degradation\b',
]

FILLER_WORDS = [
    r'\bum+\b',
    r'\buh+\b',
    r'\blike\b',
    r'\byou know\b',
    r'\bbasically\b',
    r'\bactually\b',
    r'\bhonestly\b',
    r'\bi mean\b',
    r'\bkind of\b',
    r'\bsort of\b',
]

BLAME_PATTERNS = [
    r'\bthey (didn\'?t|failed|messed up|dropped)\b',
    r'\b(wasn\'?t|isn\'?t) my (fault|responsibility|job)\b',
    r'\b(someone|somebody|others?) (else )?(should have|didn\'?t)\b',
    r'\bblame\b',
    r'\bit was (their|his|her) fault\b',
]

OWNERSHIP_PATTERNS = [
    r'\bi (decided|chose|determined|drove|led|initiated|owned)\b',
    r'\bi took (responsibility|ownership|charge|the lead)\b',
    r'\bmy (decision|approach|responsibility|initiative)\b',
    r'\bi personally\b',
    r'\bi made sure\b',
]

COMPETENCY_KEYWORDS = {
    'leadership': ['led', 'managed', 'mentored', 'coached', 'directed', 'delegated', 'team'],
    'problem_solving': ['solved', 'debugged', 'fixed', 'investigated', 'analyzed', 'root cause'],
    'communication': ['presented', 'communicated', 'explained', 'documented', 'stakeholder'],
    'collaboration': ['collaborated', 'worked with', 'team', 'cross-functional', 'partnered'],
    'innovation': ['innovative', 'new approach', 'creative', 'invented', 'proposed'],
    'adaptability': ['adapted', 'pivoted', 'changed', 'flexible', 'adjusted'],
    'customer_focus': ['customer', 'user', 'client', 'feedback', 'satisfaction'],
}


# ============================================================================
# DETERMINISTIC SCORER
# ============================================================================

class DeterministicScorer:
    """
    Extracts features and performs rule-based scoring checks.
    These checks are fast, consistent, and provide a baseline signal
    before LLM evaluation.
    """

    def __init__(self):
        # Compile regex patterns for efficiency
        self._star_patterns = {
            component: [re.compile(p, re.IGNORECASE) for p in patterns]
            for component, patterns in STAR_PATTERNS.items()
        }
        self._quantified_patterns = [re.compile(p, re.IGNORECASE) for p in QUANTIFIED_IMPACT_PATTERNS]
        self._tradeoff_patterns = [re.compile(p, re.IGNORECASE) for p in TRADEOFF_PATTERNS]
        self._edge_case_patterns = [re.compile(p, re.IGNORECASE) for p in EDGE_CASE_PATTERNS]
        self._filler_patterns = [re.compile(p, re.IGNORECASE) for p in FILLER_WORDS]
        self._blame_patterns = [re.compile(p, re.IGNORECASE) for p in BLAME_PATTERNS]
        self._ownership_patterns = [re.compile(p, re.IGNORECASE) for p in OWNERSHIP_PATTERNS]

    def extract_features(
        self,
        answer_text: str,
        question_text: str,
        question_type: QuestionType
    ) -> DeterministicFeatures:
        """Extract all deterministic features from an answer"""

        # Basic metrics
        answer_length = len(answer_text)
        words = answer_text.split()
        word_count = len(words)
        sentences = re.split(r'[.!?]+', answer_text)
        sentence_count = len([s for s in sentences if s.strip()])

        # STAR structure (for behavioral questions)
        star_components = []
        if question_type == QuestionType.BEHAVIORAL:
            for component, patterns in self._star_patterns.items():
                for pattern in patterns:
                    if pattern.search(answer_text):
                        star_components.append(component)
                        break
        has_star = len(set(star_components)) >= 3  # At least 3 of 4 components

        # Quantified impact
        quantified_metrics = []
        for pattern in self._quantified_patterns:
            matches = pattern.findall(answer_text)
            quantified_metrics.extend(matches)
        has_quantified = len(quantified_metrics) > 0

        # Tradeoffs
        tradeoff_phrases = []
        for pattern in self._tradeoff_patterns:
            matches = pattern.findall(answer_text)
            tradeoff_phrases.extend(matches)
        has_tradeoffs = len(tradeoff_phrases) > 0

        # Edge cases (technical questions)
        edge_case_phrases = []
        for pattern in self._edge_case_patterns:
            matches = pattern.findall(answer_text)
            edge_case_phrases.extend(matches)
        has_edge_cases = len(edge_case_phrases) > 0

        # Filler words
        filler_count = 0
        for pattern in self._filler_patterns:
            matches = pattern.findall(answer_text)
            filler_count += len(matches)
        uses_excessive_filler = filler_count > word_count * 0.05  # >5% filler

        # Blame patterns
        blame_phrases = []
        for pattern in self._blame_patterns:
            matches = pattern.findall(answer_text)
            blame_phrases.extend(matches)
        blames_others = len(blame_phrases) > 0

        # Question keyword coverage (relevance)
        question_keywords = self._extract_keywords(question_text)
        answer_lower = answer_text.lower()
        covered = sum(1 for kw in question_keywords if kw in answer_lower)
        keyword_coverage = covered / len(question_keywords) if question_keywords else 0.0

        # Detected competencies
        detected_competencies = []
        answer_lower = answer_text.lower()
        for competency, keywords in COMPETENCY_KEYWORDS.items():
            for kw in keywords:
                if kw in answer_lower:
                    detected_competencies.append(competency)
                    break

        return DeterministicFeatures(
            answer_length=answer_length,
            word_count=word_count,
            sentence_count=sentence_count,
            has_star_structure=has_star,
            star_components_found=list(set(star_components)),
            has_quantified_impact=has_quantified,
            quantified_metrics=quantified_metrics[:5],  # Cap at 5
            has_tradeoffs_mentioned=has_tradeoffs,
            tradeoff_phrases=tradeoff_phrases[:3],
            has_edge_cases=has_edge_cases,
            edge_case_phrases=edge_case_phrases[:3],
            uses_excessive_filler=uses_excessive_filler,
            filler_count=filler_count,
            blames_others=blames_others,
            blame_phrases=blame_phrases[:3],
            question_keyword_coverage=round(keyword_coverage, 2),
            detected_competencies=detected_competencies,
        )

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract meaningful keywords from text"""
        # Remove common words
        stop_words = {
            'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'shall',
            'can', 'need', 'to', 'of', 'in', 'for', 'on', 'with', 'at',
            'by', 'from', 'as', 'into', 'through', 'during', 'before',
            'after', 'above', 'below', 'between', 'under', 'again',
            'further', 'then', 'once', 'here', 'there', 'when', 'where',
            'why', 'how', 'all', 'each', 'few', 'more', 'most', 'other',
            'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same',
            'so', 'than', 'too', 'very', 'just', 'and', 'but', 'if',
            'or', 'because', 'until', 'while', 'about', 'against',
            'me', 'you', 'your', 'tell', 'describe', 'explain',
            'time', 'example', 'situation', 'question',
        }

        words = re.findall(r'\b[a-z]+\b', text.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        return list(set(keywords))

    def score_dimension_deterministic(
        self,
        dimension: ScoringDimension,
        features: DeterministicFeatures,
        question_type: QuestionType
    ) -> tuple[Optional[int], float, list[str]]:
        """
        Score a dimension using only deterministic features.
        Returns: (score or None, confidence, reasons)

        Returns None for score if confidence is too low to make a determination.
        """
        reasons = []

        if dimension == ScoringDimension.RELEVANCE:
            # Use keyword coverage as proxy
            coverage = features.question_keyword_coverage
            if coverage >= 0.6:
                return 4, 0.7, ["Good keyword coverage with question"]
            elif coverage >= 0.4:
                return 3, 0.6, ["Moderate keyword coverage"]
            elif coverage >= 0.2:
                return 2, 0.5, ["Low keyword coverage"]
            else:
                return 1, 0.4, ["Very low relevance to question keywords"]

        elif dimension == ScoringDimension.STRUCTURE:
            if question_type == QuestionType.BEHAVIORAL:
                star_count = len(features.star_components_found)
                if star_count == 4:
                    return 5, 0.8, ["Complete STAR structure present"]
                elif star_count == 3:
                    return 4, 0.7, [f"Good structure: {', '.join(features.star_components_found)}"]
                elif star_count == 2:
                    return 3, 0.6, [f"Partial STAR: {', '.join(features.star_components_found)}"]
                elif star_count == 1:
                    return 2, 0.5, ["Minimal structure detected"]
                else:
                    return None, 0.3, ["Cannot determine structure without LLM"]
            else:
                # For non-behavioral, we need LLM
                return None, 0.2, ["Structure evaluation requires LLM for this question type"]

        elif dimension == ScoringDimension.DEPTH_FOR_LEVEL:
            # Basic heuristics
            if features.word_count < 50:
                return 2, 0.6, ["Very short response lacks depth"]
            elif features.word_count < 100:
                return None, 0.3, ["Short response, need LLM to assess"]
            elif features.word_count > 300 and features.has_quantified_impact:
                return 4, 0.5, ["Detailed response with metrics"]
            else:
                return None, 0.2, ["Depth requires LLM evaluation"]

        elif dimension == ScoringDimension.CORRECTNESS:
            # Technical correctness needs LLM
            return None, 0.1, ["Technical correctness requires LLM"]

        elif dimension == ScoringDimension.REASONING_TRADEOFFS:
            if features.has_tradeoffs_mentioned:
                return 4, 0.6, [f"Tradeoff discussion: {features.tradeoff_phrases[0]}"]
            elif features.has_edge_cases and question_type == QuestionType.TECHNICAL:
                return 3, 0.5, ["Edge cases mentioned"]
            else:
                return None, 0.3, ["Tradeoff evaluation needs LLM"]

        elif dimension == ScoringDimension.COMMUNICATION:
            if features.uses_excessive_filler:
                return 2, 0.7, [f"Excessive filler words ({features.filler_count})"]
            elif features.sentence_count > 0:
                avg_sentence_len = features.word_count / features.sentence_count
                if avg_sentence_len > 40:
                    return 2, 0.5, ["Very long sentences may hurt clarity"]
                elif 10 <= avg_sentence_len <= 25:
                    return None, 0.3, ["Sentence length looks reasonable, need LLM"]
            return None, 0.2, ["Communication quality requires LLM"]

        elif dimension == ScoringDimension.OWNERSHIP:
            if features.blames_others:
                return 1, 0.8, [f"Blame pattern detected: {features.blame_phrases[0]}"]
            # Check for ownership language
            answer_lower = features.answer_length  # We'd need the text here
            # This is a limitation - we only have features, not raw text
            return None, 0.2, ["Ownership evaluation requires LLM"]

        elif dimension == ScoringDimension.IMPACT:
            if features.has_quantified_impact:
                metric_count = len(features.quantified_metrics)
                if metric_count >= 3:
                    return 5, 0.7, [f"Strong quantification: {features.quantified_metrics[:3]}"]
                elif metric_count >= 1:
                    return 4, 0.6, [f"Some quantification: {features.quantified_metrics[0]}"]
            else:
                return 2, 0.5, ["No quantified metrics found"]

        elif dimension == ScoringDimension.PROFESSIONALISM:
            if features.blames_others:
                return 2, 0.6, ["Blame language affects professionalism"]
            return None, 0.1, ["Professionalism requires LLM"]

        return None, 0.0, ["Unknown dimension"]

    def get_red_flags(self, features: DeterministicFeatures) -> list[dict]:
        """Extract red flags from features"""
        red_flags = []

        if features.blames_others:
            red_flags.append({
                'flag': 'Blames others instead of taking ownership',
                'severity': 'high',
                'evidence': features.blame_phrases[0] if features.blame_phrases else None
            })

        if features.uses_excessive_filler:
            red_flags.append({
                'flag': f'Excessive filler words ({features.filler_count})',
                'severity': 'medium',
                'evidence': None
            })

        if features.word_count < 30:
            red_flags.append({
                'flag': 'Very short response may indicate lack of depth',
                'severity': 'medium',
                'evidence': None
            })

        if features.question_keyword_coverage < 0.1:
            red_flags.append({
                'flag': 'Response may not address the question',
                'severity': 'high',
                'evidence': None
            })

        return red_flags


# Singleton instance
_deterministic_scorer: Optional[DeterministicScorer] = None


def get_deterministic_scorer() -> DeterministicScorer:
    """Get singleton deterministic scorer instance"""
    global _deterministic_scorer
    if _deterministic_scorer is None:
        _deterministic_scorer = DeterministicScorer()
    return _deterministic_scorer
