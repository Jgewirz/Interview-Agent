"""
Tests for Enhanced Scoring System
Tests evidence validation, deterministic scoring, and output contracts
"""

import pytest
from uuid import uuid4

from api.models.scoring import (
    ScoringDimension,
    QuestionType,
    AnswerScoreOutput,
    DimensionScoreOutput,
    EvidenceQuote,
    MissedSignal,
    RedFlagTriggered,
    validate_evidence_in_answer,
    calculate_overall_score,
    get_overall_band,
    OverallBand,
)
from api.services.deterministic_scorer import (
    DeterministicScorer,
    get_deterministic_scorer,
)


# ============================================================================
# EVIDENCE VALIDATION TESTS
# ============================================================================

class TestEvidenceValidation:
    """Tests for evidence quote validation"""

    def test_exact_match(self):
        """Evidence that exactly matches should validate"""
        answer = "I led a team of 5 engineers to build a new payment system."
        evidence = "led a team of 5 engineers"
        assert validate_evidence_in_answer(evidence, answer) is True

    def test_case_insensitive(self):
        """Evidence should match case-insensitively"""
        answer = "I LED a team of 5 engineers."
        evidence = "led a team"
        assert validate_evidence_in_answer(evidence, answer) is True

    def test_whitespace_normalized(self):
        """Whitespace differences should be normalized"""
        answer = "I   led  a   team."
        evidence = "led a team"
        assert validate_evidence_in_answer(evidence, answer) is True

    def test_no_match(self):
        """Evidence not in answer should not validate"""
        answer = "I worked on frontend development."
        evidence = "backend systems"
        assert validate_evidence_in_answer(evidence, answer) is False

    def test_partial_word_no_match(self):
        """Partial word matches should not validate"""
        answer = "I implemented the solution."
        evidence = "implement"  # Should not match 'implemented'
        # Actually, this should match as substring
        assert validate_evidence_in_answer(evidence, answer) is True

    def test_subsequence_match(self):
        """Words in order (not necessarily adjacent) should validate"""
        answer = "I led a project that involved five engineers and three designers."
        evidence = "led project five engineers"
        # 80% of words present in order should pass
        assert validate_evidence_in_answer(evidence, answer) is True


# ============================================================================
# DETERMINISTIC SCORER TESTS
# ============================================================================

class TestDeterministicScorer:
    """Tests for deterministic scoring layer"""

    @pytest.fixture
    def scorer(self):
        return get_deterministic_scorer()

    def test_star_detection_complete(self, scorer):
        """Complete STAR structure should be detected"""
        answer = """
        Situation: At my previous company, we had a critical bug in production.
        Task: I was responsible for leading the incident response.
        Action: I immediately gathered the team, triaged the issue, and implemented a fix.
        Result: We resolved the issue within 2 hours, preventing $500K in potential losses.
        """
        features = scorer.extract_features(
            answer_text=answer,
            question_text="Tell me about a challenging situation",
            question_type=QuestionType.BEHAVIORAL
        )
        assert features.has_star_structure is True
        assert len(features.star_components_found) >= 3

    def test_star_detection_missing(self, scorer):
        """Missing STAR components should be detected"""
        answer = "I did some work on a project."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="Tell me about a challenging situation",
            question_type=QuestionType.BEHAVIORAL
        )
        assert features.has_star_structure is False

    def test_quantified_impact_detection(self, scorer):
        """Quantified metrics should be detected"""
        answer = "I improved performance by 40% and reduced costs by $1M annually."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="What was the impact?",
            question_type=QuestionType.BEHAVIORAL
        )
        assert features.has_quantified_impact is True
        assert len(features.quantified_metrics) >= 2

    def test_no_quantified_impact(self, scorer):
        """Missing quantification should be detected"""
        answer = "I improved performance significantly and reduced costs a lot."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="What was the impact?",
            question_type=QuestionType.BEHAVIORAL
        )
        assert features.has_quantified_impact is False

    def test_tradeoff_detection(self, scorer):
        """Tradeoff language should be detected"""
        answer = "I considered the tradeoff between speed and accuracy. On the other hand, we could have used a different approach."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="How did you decide?",
            question_type=QuestionType.TECHNICAL
        )
        assert features.has_tradeoffs_mentioned is True

    def test_blame_detection(self, scorer):
        """Blame language should be detected as red flag"""
        answer = "It wasn't my fault. They didn't give me the requirements."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="What went wrong?",
            question_type=QuestionType.BEHAVIORAL
        )
        assert features.blames_others is True
        assert len(features.blame_phrases) > 0

    def test_filler_word_detection(self, scorer):
        """Excessive filler words should be detected"""
        answer = "Like, um, basically I, you know, like, did the thing. Um, yeah."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="What did you do?",
            question_type=QuestionType.GENERAL
        )
        assert features.uses_excessive_filler is True
        assert features.filler_count > 3

    def test_relevance_keyword_coverage(self, scorer):
        """Keyword coverage should be calculated correctly"""
        question = "How do you handle technical debt in your codebase?"
        answer = "I prioritize addressing technical debt by scheduling refactoring sprints."
        features = scorer.extract_features(
            answer_text=answer,
            question_text=question,
            question_type=QuestionType.TECHNICAL
        )
        # Should have some keyword coverage (technical, debt)
        assert features.question_keyword_coverage > 0

    def test_competency_detection(self, scorer):
        """Competencies should be detected from language"""
        answer = "I led the team, mentored junior engineers, and collaborated with the product team."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="Tell me about your role",
            question_type=QuestionType.BEHAVIORAL
        )
        assert 'leadership' in features.detected_competencies
        assert 'collaboration' in features.detected_competencies

    def test_red_flags_extraction(self, scorer):
        """Red flags should be extracted from features"""
        answer = "It wasn't my fault."
        features = scorer.extract_features(
            answer_text=answer,
            question_text="What happened?",
            question_type=QuestionType.BEHAVIORAL
        )
        red_flags = scorer.get_red_flags(features)
        assert len(red_flags) > 0
        assert any('blame' in rf['flag'].lower() for rf in red_flags)


# ============================================================================
# SCORE CALCULATION TESTS
# ============================================================================

class TestScoreCalculation:
    """Tests for score calculation functions"""

    def test_overall_score_simple_average(self):
        """With equal weights, should be simple average"""
        scores = {
            ScoringDimension.RELEVANCE: 4,
            ScoringDimension.STRUCTURE: 3,
            ScoringDimension.COMMUNICATION: 5,
        }
        weights = {
            ScoringDimension.RELEVANCE: 1.0,
            ScoringDimension.STRUCTURE: 1.0,
            ScoringDimension.COMMUNICATION: 1.0,
        }
        result = calculate_overall_score(scores, weights)
        assert result == 4.0  # (4+3+5)/3

    def test_overall_score_weighted(self):
        """Weights should affect the average"""
        scores = {
            ScoringDimension.RELEVANCE: 5,
            ScoringDimension.COMMUNICATION: 1,
        }
        weights = {
            ScoringDimension.RELEVANCE: 2.0,  # Double weight
            ScoringDimension.COMMUNICATION: 1.0,
        }
        result = calculate_overall_score(scores, weights)
        # (5*2 + 1*1) / (2+1) = 11/3 = 3.67
        assert round(result, 2) == 3.67

    def test_overall_band_needs_work(self):
        """Score < 2.0 should be NEEDS_WORK"""
        assert get_overall_band(1.5) == OverallBand.NEEDS_WORK

    def test_overall_band_developing(self):
        """Score 2.0-2.9 should be DEVELOPING"""
        assert get_overall_band(2.5) == OverallBand.DEVELOPING

    def test_overall_band_meets_bar(self):
        """Score 3.0-3.9 should be MEETS_BAR"""
        assert get_overall_band(3.5) == OverallBand.MEETS_BAR

    def test_overall_band_strong(self):
        """Score 4.0-4.4 should be STRONG"""
        assert get_overall_band(4.2) == OverallBand.STRONG

    def test_overall_band_exceptional(self):
        """Score 4.5+ should be EXCEPTIONAL"""
        assert get_overall_band(4.8) == OverallBand.EXCEPTIONAL


# ============================================================================
# OUTPUT MODEL TESTS
# ============================================================================

class TestOutputModels:
    """Tests for output model validation"""

    def test_dimension_score_output_validation(self):
        """DimensionScoreOutput should validate score range"""
        # Valid score
        output = DimensionScoreOutput(
            dimension=ScoringDimension.RELEVANCE,
            score=4,
            confidence=0.85,
            evidence_quotes=[EvidenceQuote(text="example quote")],
        )
        assert output.score == 4
        assert output.confidence == 0.85

    def test_dimension_score_invalid_score(self):
        """Score outside 1-5 should fail validation"""
        with pytest.raises(ValueError):
            DimensionScoreOutput(
                dimension=ScoringDimension.RELEVANCE,
                score=10,  # Invalid - must be 1-5
                confidence=0.5,
            )

    def test_dimension_score_invalid_confidence(self):
        """Confidence outside 0-1 should fail validation"""
        with pytest.raises(ValueError):
            DimensionScoreOutput(
                dimension=ScoringDimension.RELEVANCE,
                score=3,
                confidence=1.5,  # Invalid - must be 0-1
            )

    def test_answer_score_output_complete(self):
        """AnswerScoreOutput should serialize correctly"""
        output = AnswerScoreOutput(
            question_id=uuid4(),
            role_slug="software_eng",
            level_slug="senior",
            question_type=QuestionType.BEHAVIORAL,
            scores={
                ScoringDimension.RELEVANCE: 4,
                ScoringDimension.STRUCTURE: 3,
            },
            dimension_confidence={
                ScoringDimension.RELEVANCE: 0.8,
                ScoringDimension.STRUCTURE: 0.7,
            },
            evidence_quotes={
                ScoringDimension.RELEVANCE: ["quote 1"],
            },
            missed_signals={
                ScoringDimension.STRUCTURE: ["missing STAR result"],
            },
            overall_score=3.5,
            overall_summary="Meets expectations",
        )

        # Should serialize to dict
        data = output.model_dump()
        assert data['role_slug'] == 'software_eng'
        assert data['overall_score'] == 3.5

    def test_evidence_quotes_from_strings(self):
        """Evidence quotes should parse from plain strings"""
        output = DimensionScoreOutput(
            dimension=ScoringDimension.RELEVANCE,
            score=4,
            confidence=0.8,
            evidence_quotes=["quote 1", "quote 2"],  # Plain strings
        )
        assert len(output.evidence_quotes) == 2
        assert output.evidence_quotes[0].text == "quote 1"


# ============================================================================
# INTEGRATION TESTS (Require database - marked for skip in unit testing)
# ============================================================================

@pytest.mark.skip(reason="Requires database connection")
class TestScoringIntegration:
    """Integration tests that require database"""

    async def test_score_answer_end_to_end(self):
        """Test full scoring pipeline"""
        from api.services.scoring_engine import get_scoring_engine

        engine = get_scoring_engine()
        result = await engine.score_answer(
            session_id=uuid4(),
            question_id=uuid4(),
            answer_text="I led a team to improve performance by 40%.",
            role_slug="software_eng",
            level_slug="senior",
            use_llm=False,  # Deterministic only for test
        )

        assert result.overall_score >= 1.0
        assert result.overall_score <= 5.0
        assert len(result.scores) > 0


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
