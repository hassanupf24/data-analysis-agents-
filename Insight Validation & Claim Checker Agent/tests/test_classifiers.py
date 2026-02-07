"""
Tests for Claim Classifier

Tests deterministic classification of claims into types.
"""

import pytest
from insight_validation_agent.classifiers import ClaimClassifier
from insight_validation_agent.schemas import ClaimInput, ClaimType


@pytest.fixture
def classifier():
    """Create a classifier instance."""
    return ClaimClassifier()


class TestClaimClassification:
    """Test claim type classification."""
    
    def test_descriptive_claim(self, classifier):
        """Test classification of descriptive claims."""
        claim = ClaimInput(
            claim_id="d1",
            claim_text="The average customer age is 35 years."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.DESCRIPTIVE
    
    def test_comparative_claim(self, classifier):
        """Test classification of comparative claims."""
        claim = ClaimInput(
            claim_id="c1",
            claim_text="Revenue in Q1 was 25% higher than in Q4."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.COMPARATIVE
    
    def test_correlational_claim(self, classifier):
        """Test classification of correlational claims."""
        claim = ClaimInput(
            claim_id="cor1",
            claim_text="Customer satisfaction is strongly correlated with purchase frequency."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.CORRELATIONAL
    
    def test_causal_claim(self, classifier):
        """Test classification of causal claims."""
        claim = ClaimInput(
            claim_id="cau1",
            claim_text="The marketing campaign caused a 50% increase in sales."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.CAUSAL
    
    def test_predictive_claim(self, classifier):
        """Test classification of predictive claims."""
        claim = ClaimInput(
            claim_id="p1",
            claim_text="Based on current trends, revenue will exceed $1M next quarter."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.PREDICTIVE
    
    def test_prescriptive_claim(self, classifier):
        """Test classification of prescriptive claims."""
        claim = ClaimInput(
            claim_id="pr1",
            claim_text="Companies should invest more in customer retention programs."
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.PRESCRIPTIVE
    
    def test_explicit_claim_type_used(self, classifier):
        """Test that explicit claim type is respected."""
        claim = ClaimInput(
            claim_id="e1",
            claim_text="The sky is blue.",
            claim_type=ClaimType.CAUSAL  # Override
        )
        claim_type, confidence = classifier.classify(claim)
        assert claim_type == ClaimType.CAUSAL
        assert confidence == 1.0


class TestVariableExtraction:
    """Test variable extraction from claims."""
    
    def test_extract_quoted_variables(self, classifier):
        """Test extraction of quoted variable names."""
        claim = ClaimInput(
            claim_id="v1",
            claim_text="The 'customer_age' variable shows a normal distribution."
        )
        variables = classifier.extract_variables(claim)
        assert "customer_age" in variables
    
    def test_extract_underscored_variables(self, classifier):
        """Test extraction of underscore-separated variable names."""
        claim = ClaimInput(
            claim_id="v2",
            claim_text="The total_sales metric increased significantly."
        )
        variables = classifier.extract_variables(claim)
        assert "total_sales" in variables
    
    def test_use_provided_variables(self, classifier):
        """Test that provided variables are used."""
        claim = ClaimInput(
            claim_id="v3",
            claim_text="Sales increased.",
            variables_mentioned=["sales", "revenue"]
        )
        variables = classifier.extract_variables(claim)
        assert variables == ["sales", "revenue"]


class TestQuantifierExtraction:
    """Test quantifier extraction from claims."""
    
    def test_extract_percentages(self, classifier):
        """Test extraction of percentage values."""
        claim = ClaimInput(
            claim_id="q1",
            claim_text="Sales increased by 50%."
        )
        quantifiers = classifier.extract_quantifiers(claim)
        assert "50%" in quantifiers
    
    def test_extract_relative_terms(self, classifier):
        """Test extraction of relative terms."""
        claim = ClaimInput(
            claim_id="q2",
            claim_text="Revenue doubled compared to last year."
        )
        quantifiers = classifier.extract_quantifiers(claim)
        assert any("double" in q.lower() for q in quantifiers)


class TestOverstatementDetection:
    """Test overstatement detection."""
    
    def test_detect_absolute_terms(self, classifier):
        """Test detection of absolute terms."""
        claim = ClaimInput(
            claim_id="o1",
            claim_text="All customers prefer the new product."
        )
        is_overstated, words = classifier.detect_overstatement_risk(claim)
        assert is_overstated
        assert "all" in words
    
    def test_no_overstatement(self, classifier):
        """Test that moderate claims are not flagged."""
        claim = ClaimInput(
            claim_id="o2",
            claim_text="Most customers prefer the new product."
        )
        is_overstated, words = classifier.detect_overstatement_risk(claim)
        assert not is_overstated


class TestHedgingDetection:
    """Test hedging language detection."""
    
    def test_detect_hedging(self, classifier):
        """Test detection of hedging words."""
        claim = ClaimInput(
            claim_id="h1",
            claim_text="The data suggests that there may be a relationship."
        )
        has_hedging, words = classifier.detect_hedging(claim)
        assert has_hedging
        assert "suggests" in words or "may" in words
    
    def test_no_hedging(self, classifier):
        """Test that direct claims are not flagged as hedged."""
        claim = ClaimInput(
            claim_id="h2",
            claim_text="There is a strong relationship between X and Y."
        )
        has_hedging, words = classifier.detect_hedging(claim)
        assert not has_hedging


class TestCausalLanguageDetection:
    """Test causal language detection."""
    
    def test_detect_causal_language(self, classifier):
        """Test detection of causal language."""
        claim = ClaimInput(
            claim_id="cl1",
            claim_text="Higher prices lead to lower demand."
        )
        has_causal = classifier.check_causation_language(claim)
        assert has_causal
    
    def test_no_causal_language(self, classifier):
        """Test that correlational claims are not flagged as causal."""
        claim = ClaimInput(
            claim_id="cl2",
            claim_text="Price is associated with demand levels."
        )
        has_causal = classifier.check_causation_language(claim)
        assert not has_causal
