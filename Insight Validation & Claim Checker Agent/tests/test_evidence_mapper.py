"""
Tests for Evidence Mapper

Tests deterministic mapping of evidence to claims.
"""

import pytest
from insight_validation_agent.evidence_mapper import EvidenceMapper
from insight_validation_agent.schemas import (
    ClaimInput,
    EvidenceInput,
    EvidenceType,
    StatisticalEvidence,
    CorrelationEvidence,
    DescriptiveEvidence,
    ValidationConfig,
    ClaimType,
)


@pytest.fixture
def config():
    """Create a default validation config."""
    return ValidationConfig()


@pytest.fixture
def mapper(config):
    """Create an evidence mapper instance."""
    return EvidenceMapper(config)


class TestEvidenceMapping:
    """Test evidence-to-claim mapping."""
    
    def test_explicit_link_mapping(self, mapper):
        """Test that explicitly linked evidence is matched."""
        claim = ClaimInput(
            claim_id="c1",
            claim_text="Sales increased by 50%.",
            claim_type=ClaimType.DESCRIPTIVE
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e1",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                description="Sales comparison year-over-year",
                related_claim_ids=["c1"]
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(claim, evidence, [])
        assert len(mappings) == 1
        assert mappings[0].evidence_id == "e1"
        assert mappings[0].relevance_score == 1.0
    
    def test_variable_based_mapping(self, mapper):
        """Test mapping based on variable name matching."""
        claim = ClaimInput(
            claim_id="c2",
            claim_text="Customer satisfaction is key.",
            claim_type=ClaimType.DESCRIPTIVE
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e2",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                description="Customer satisfaction scores averaged 4.5",
                related_claim_ids=[]
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(
            claim, evidence, ["customer", "satisfaction"]
        )
        assert len(mappings) >= 1
    
    def test_no_match_for_unrelated_evidence(self, mapper):
        """Test that unrelated evidence is not matched."""
        claim = ClaimInput(
            claim_id="c3",
            claim_text="Product quality improved.",
            claim_type=ClaimType.DESCRIPTIVE
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e3",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                description="Weather data for March 2023",
                related_claim_ids=[]
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(claim, evidence, ["quality"])
        assert len(mappings) == 0


class TestSupportDirectionAssessment:
    """Test assessment of whether evidence supports or contradicts claims."""
    
    def test_significant_statistical_test_supports(self, mapper):
        """Test that significant p-value indicates support."""
        claim = ClaimInput(
            claim_id="c4",
            claim_text="Groups differ significantly.",
            claim_type=ClaimType.COMPARATIVE
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e4",
                evidence_type=EvidenceType.STATISTICAL_TEST,
                description="T-test between groups",
                related_claim_ids=["c4"],
                statistical=StatisticalEvidence(
                    test_name="Independent t-test",
                    statistic_value=3.5,
                    p_value=0.001,
                    sample_size=100
                )
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(claim, evidence, [])
        assert len(mappings) == 1
        assert mappings[0].supports_claim == True
        assert "significant" in mappings[0].interpretation.lower()
    
    def test_non_significant_statistical_test_contradicts(self, mapper):
        """Test that non-significant p-value indicates contradiction."""
        claim = ClaimInput(
            claim_id="c5",
            claim_text="There is a significant difference.",
            claim_type=ClaimType.COMPARATIVE
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e5",
                evidence_type=EvidenceType.STATISTICAL_TEST,
                description="T-test between groups",
                related_claim_ids=["c5"],
                statistical=StatisticalEvidence(
                    test_name="Independent t-test",
                    statistic_value=0.5,
                    p_value=0.6,  # Not significant
                    sample_size=100
                )
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(claim, evidence, [])
        assert len(mappings) == 1
        assert mappings[0].supports_claim == False
    
    def test_strong_correlation_supports(self, mapper):
        """Test that strong correlation supports correlational claims."""
        claim = ClaimInput(
            claim_id="c6",
            claim_text="X is correlated with Y.",
            claim_type=ClaimType.CORRELATIONAL
        )
        
        evidence = [
            EvidenceInput(
                evidence_id="e6",
                evidence_type=EvidenceType.CORRELATION_ANALYSIS,
                description="Correlation analysis between X and Y",
                related_claim_ids=["c6"],
                correlation=CorrelationEvidence(
                    variable_1="X",
                    variable_2="Y",
                    correlation_coefficient=0.85,
                    p_value=0.001
                )
            )
        ]
        
        mappings = mapper.map_evidence_to_claim(claim, evidence, [])
        assert len(mappings) == 1
        assert mappings[0].supports_claim == True
        assert "strong" in mappings[0].interpretation.lower()


class TestEvidenceStrengthCalculation:
    """Test evidence strength calculation."""
    
    def test_all_supporting_evidence(self, mapper):
        """Test strength calculation with all supporting evidence."""
        from insight_validation_agent.schemas import EvidenceMapping
        
        mappings = [
            EvidenceMapping(
                evidence_id="e1",
                evidence_type=EvidenceType.STATISTICAL_TEST,
                relevance_score=0.9,
                supports_claim=True,
                interpretation="Supports"
            ),
            EvidenceMapping(
                evidence_id="e2",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                relevance_score=0.8,
                supports_claim=True,
                interpretation="Supports"
            )
        ]
        
        strength = mapper.calculate_evidence_strength(mappings)
        assert strength.total_evidence_pieces == 2
        assert strength.supporting_evidence == 2
        assert strength.contradicting_evidence == 0
        assert strength.overall_weight > 0.9
    
    def test_mixed_evidence(self, mapper):
        """Test strength calculation with mixed evidence."""
        from insight_validation_agent.schemas import EvidenceMapping
        
        mappings = [
            EvidenceMapping(
                evidence_id="e1",
                evidence_type=EvidenceType.STATISTICAL_TEST,
                relevance_score=0.9,
                supports_claim=True,
                interpretation="Supports"
            ),
            EvidenceMapping(
                evidence_id="e2",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                relevance_score=0.8,
                supports_claim=False,
                interpretation="Contradicts"
            )
        ]
        
        strength = mapper.calculate_evidence_strength(mappings)
        assert strength.total_evidence_pieces == 2
        assert strength.supporting_evidence == 1
        assert strength.contradicting_evidence == 1
        assert abs(strength.overall_weight) < 0.2  # Roughly balanced
    
    def test_no_evidence(self, mapper):
        """Test strength calculation with no evidence."""
        strength = mapper.calculate_evidence_strength([])
        assert strength.total_evidence_pieces == 0
        assert strength.overall_weight == 0.0


class TestUnusedEvidenceDetection:
    """Test detection of unused evidence."""
    
    def test_find_unused_evidence(self, mapper):
        """Test finding evidence not matched to any claim."""
        from insight_validation_agent.schemas import EvidenceMapping
        
        all_evidence = [
            EvidenceInput(
                evidence_id="e1",
                evidence_type=EvidenceType.STATISTICAL_TEST,
                description="Used evidence"
            ),
            EvidenceInput(
                evidence_id="e2",
                evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                description="Unused evidence"
            )
        ]
        
        all_mappings = {
            "c1": [
                EvidenceMapping(
                    evidence_id="e1",
                    evidence_type=EvidenceType.STATISTICAL_TEST,
                    relevance_score=0.9,
                    supports_claim=True,
                    interpretation="Used"
                )
            ]
        }
        
        unused = mapper.find_unused_evidence(all_evidence, all_mappings)
        assert "e2" in unused
        assert "e1" not in unused
