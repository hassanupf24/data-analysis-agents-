"""
Tests for the main Insight Validation Agent

Integration tests for the full validation pipeline.
"""

import pytest
from insight_validation_agent import (
    InsightValidationAgent,
    ValidationRequest,
    ClaimInput,
    EvidenceInput,
    ValidationConfig,
    EvidenceType,
    ClaimType,
    SupportLevel,
    FlagType,
)
from insight_validation_agent.schemas import (
    StatisticalEvidence,
    CorrelationEvidence,
    DescriptiveEvidence,
)


@pytest.fixture
def agent():
    """Create an agent instance."""
    return InsightValidationAgent(verbose=False)


class TestBasicValidation:
    """Test basic validation functionality."""
    
    def test_validate_single_supported_claim(self, agent):
        """Test validation of a well-supported claim."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="The average customer age is 35 years."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                    description="Average customer age calculated as 35 years",
                    related_claim_ids=["c1"],
                    descriptive=DescriptiveEvidence(
                        metric_name="average_age",
                        value=35,
                        unit="years"
                    )
                )
            ]
        )
        
        result = agent.validate(request)
        
        assert result.validation_table.total_claims == 1
        assert result.claim_results[0].is_supported
        assert result.metadata.validation_id is not None
    
    def test_validate_unsupported_claim(self, agent):
        """Test that claims without evidence are flagged."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Sales tripled in the last quarter."
                )
            ],
            evidence=[]  # No evidence
        )
        
        result = agent.validate(request)
        
        assert result.validation_table.total_claims == 1
        assert result.validation_table.unsupported_claims == 1
        assert not result.claim_results[0].is_supported
        
        # Should have insufficent evidence flag
        assessment = result.claim_results[0].assessment
        assert assessment.support_level == SupportLevel.INSUFFICIENT_EVIDENCE
    
    def test_validate_multiple_claims(self, agent):
        """Test validation of multiple claims."""
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="Claim one is valid."),
                ClaimInput(claim_id="c2", claim_text="Claim two is also valid."),
                ClaimInput(claim_id="c3", claim_text="Claim three is valid too."),
            ],
            evidence=[]
        )
        
        result = agent.validate(request)
        
        assert result.validation_table.total_claims == 3
        assert len(result.claim_results) == 3


class TestCausalityDetection:
    """Test correlation vs causation detection."""
    
    def test_flag_correlation_as_causation(self, agent):
        """Test that causal claims with only correlational evidence are flagged."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Higher prices cause lower customer satisfaction."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.CORRELATION_ANALYSIS,
                    description="Correlation between price and satisfaction",
                    related_claim_ids=["c1"],
                    correlation=CorrelationEvidence(
                        variable_1="price",
                        variable_2="satisfaction",
                        correlation_coefficient=-0.65,
                        p_value=0.01
                    )
                )
            ]
        )
        
        result = agent.validate(request)
        
        # Should detect causal claim type
        assert result.claim_results[0].detected_claim_type == ClaimType.CAUSAL
        
        # Should flag correlation-as-causation
        flags = result.claim_results[0].flags
        flag_types = [f.flag_type for f in flags]
        assert FlagType.CORRELATION_AS_CAUSATION in flag_types
    
    def test_correlational_claim_not_flagged(self, agent):
        """Test that properly worded correlational claims are not flagged."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Price is negatively correlated with customer satisfaction."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.CORRELATION_ANALYSIS,
                    description="Correlation between price and satisfaction",
                    related_claim_ids=["c1"],
                    correlation=CorrelationEvidence(
                        variable_1="price",
                        variable_2="satisfaction",
                        correlation_coefficient=-0.65,
                        p_value=0.01
                    )
                )
            ]
        )
        
        result = agent.validate(request)
        
        # Should detect correlational claim type
        assert result.claim_results[0].detected_claim_type == ClaimType.CORRELATIONAL
        
        # Should NOT flag correlation-as-causation
        flags = result.claim_results[0].flags
        flag_types = [f.flag_type for f in flags]
        assert FlagType.CORRELATION_AS_CAUSATION not in flag_types


class TestOverstatementDetection:
    """Test overstatement detection."""
    
    def test_flag_overstated_claim(self, agent):
        """Test that overstated claims are flagged."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="All customers always prefer our product."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.AGGREGATION,
                    description="70% of customers indicated preference",
                    related_claim_ids=["c1"]
                )
            ]
        )
        
        result = agent.validate(request)
        
        # Should flag overstatement
        flags = result.claim_results[0].flags
        flag_types = [f.flag_type for f in flags]
        assert FlagType.OVERSTATED_CLAIM in flag_types


class TestReportGeneration:
    """Test report generation."""
    
    def test_validation_table_generated(self, agent):
        """Test that validation table is properly generated."""
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="Descriptive claim about average."),
                ClaimInput(claim_id="c2", claim_text="Sales were higher than last year."),
            ],
            evidence=[]
        )
        
        result = agent.validate(request)
        table = result.validation_table
        
        assert table.total_claims == 2
        assert len(table.rows) == 2
        assert "by_claim_type" in table.model_dump()
        assert "by_support_level" in table.model_dump()
    
    def test_evidence_summary_generated(self, agent):
        """Test that evidence summary is generated."""
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="A simple claim.")
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.STATISTICAL_TEST,
                    description="Test result"
                ),
                EvidenceInput(
                    evidence_id="e2",
                    evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                    description="Unused evidence"
                )
            ]
        )
        
        result = agent.validate(request)
        summary = result.evidence_summary
        
        assert summary.total_evidence_pieces == 2
        assert len(summary.evidence_by_type) > 0
    
    def test_metadata_complete(self, agent):
        """Test that metadata is complete."""
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="Test claim.")
            ],
            request_id="test-request-123"
        )
        
        result = agent.validate(request)
        metadata = result.metadata
        
        assert metadata.validation_id is not None
        assert metadata.request_id == "test-request-123"
        assert metadata.duration_seconds >= 0
        assert metadata.agent_version == "1.0.0"
        assert metadata.input_hash is not None
    
    def test_assumptions_and_limitations_included(self, agent):
        """Test that assumptions and limitations are included."""
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="Test claim.")
            ]
        )
        
        result = agent.validate(request)
        
        assert len(result.assumptions) > 0
        assert len(result.limitations) > 0


class TestDeterminism:
    """Test deterministic behavior."""
    
    def test_same_input_same_output(self, agent):
        """Test that same input produces same output."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Revenue increased by 25%."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
                    description="Revenue change: +25%",
                    related_claim_ids=["c1"]
                )
            ]
        )
        
        result1 = agent.validate(request)
        result2 = agent.validate(request)
        
        # Core results should be identical
        assert result1.claim_results[0].is_supported == result2.claim_results[0].is_supported
        assert (result1.claim_results[0].assessment.support_level == 
                result2.claim_results[0].assessment.support_level)
        assert result1.metadata.input_hash == result2.metadata.input_hash


class TestEdgeCases:
    """Test edge cases."""
    
    def test_very_long_claim(self, agent):
        """Test handling of very long claims."""
        long_text = "This is a claim. " * 100
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text=long_text)
            ]
        )
        
        result = agent.validate(request)
        assert result.validation_table.total_claims == 1
    
    def test_special_characters_in_claim(self, agent):
        """Test handling of special characters."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Revenue increased by 25% (p < 0.05) according to the t-test."
                )
            ]
        )
        
        result = agent.validate(request)
        assert result.validation_table.total_claims == 1
    
    def test_unicode_in_claim(self, agent):
        """Test handling of unicode characters."""
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="The μ value is 3.14 and σ is 0.5."
                )
            ]
        )
        
        result = agent.validate(request)
        assert result.validation_table.total_claims == 1


class TestConfiguration:
    """Test configuration options."""
    
    def test_custom_alpha_level(self):
        """Test validation with custom significance level."""
        agent = InsightValidationAgent()
        
        config = ValidationConfig(default_alpha=0.01)
        
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Groups are significantly different."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.STATISTICAL_TEST,
                    description="T-test result",
                    related_claim_ids=["c1"],
                    statistical=StatisticalEvidence(
                        test_name="t-test",
                        statistic_value=2.0,
                        p_value=0.03  # Significant at 0.05, not at 0.01
                    )
                )
            ],
            config=config
        )
        
        result = agent.validate(request)
        
        # With alpha=0.01, p=0.03 should not be significant
        mapping = result.claim_results[0].evidence_mappings[0]
        assert mapping.supports_claim == False
    
    def test_strict_mode(self):
        """Test strict mode configuration."""
        agent = InsightValidationAgent()
        
        config = ValidationConfig(strict_mode=True)
        
        request = ValidationRequest(
            claims=[
                ClaimInput(claim_id="c1", claim_text="Test claim.")
            ],
            config=config
        )
        
        result = agent.validate(request)
        assert result.metadata.config_used["strict_mode"] == True
