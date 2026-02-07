"""
Example: Basic Usage of Insight Validation Agent

This example demonstrates how to validate analytical claims
against evidence using the InsightValidationAgent.
"""

from insight_validation_agent import (
    InsightValidationAgent,
    ValidationRequest,
    ClaimInput,
    EvidenceInput,
    EvidenceType,
    ValidationConfig,
)
from insight_validation_agent.schemas import (
    StatisticalEvidence,
    CorrelationEvidence,
    DescriptiveEvidence,
    AggregationEvidence,
)


def main():
    """Run the basic usage example."""
    
    print("=" * 60)
    print("Insight Validation Agent - Basic Usage Example")
    print("=" * 60)
    
    # Initialize the agent
    agent = InsightValidationAgent(verbose=True)
    
    # Define claims to validate
    claims = [
        # Claim 1: Well-supported descriptive claim
        ClaimInput(
            claim_id="claim_001",
            claim_text="The average customer age is 35 years, with most customers falling between 25-45.",
            source="Customer Analysis Report, Section 2.1"
        ),
        
        # Claim 2: Comparative claim with supporting evidence
        ClaimInput(
            claim_id="claim_002",
            claim_text="Q4 revenue was 23% higher than Q3 revenue.",
            source="Quarterly Report Summary"
        ),
        
        # Claim 3: Causal claim that may be overstated
        ClaimInput(
            claim_id="claim_003",
            claim_text="The new marketing campaign caused sales to increase by 50%.",
            source="Marketing Effectiveness Analysis"
        ),
        
        # Claim 4: Unsupported claim (no matching evidence)
        ClaimInput(
            claim_id="claim_004",
            claim_text="Customer churn will decrease by 20% next quarter.",
            source="Projection Document"
        ),
        
        # Claim 5: Properly worded correlational claim
        ClaimInput(
            claim_id="claim_005",
            claim_text="Customer satisfaction scores are positively correlated with purchase frequency.",
            source="Customer Behavior Analysis"
        ),
    ]
    
    # Define evidence
    evidence = [
        # Evidence for claim_001
        EvidenceInput(
            evidence_id="ev_001",
            evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
            description="Customer age statistics from CRM data",
            related_claim_ids=["claim_001"],
            descriptive=DescriptiveEvidence(
                metric_name="average_customer_age",
                value=35.2,
                unit="years",
                scope="All active customers (n=10,234)"
            )
        ),
        
        # Evidence for claim_002
        EvidenceInput(
            evidence_id="ev_002",
            evidence_type=EvidenceType.DESCRIPTIVE_STATISTIC,
            description="Quarterly revenue comparison",
            related_claim_ids=["claim_002"],
            descriptive=DescriptiveEvidence(
                metric_name="Q4_revenue",
                value=12300000,
                unit="USD",
                comparison_value=10000000,
                comparison_scope="Q3 revenue"
            )
        ),
        
        EvidenceInput(
            evidence_id="ev_002b",
            evidence_type=EvidenceType.STATISTICAL_TEST,
            description="Statistical test of revenue difference",
            related_claim_ids=["claim_002"],
            statistical=StatisticalEvidence(
                test_name="Welch's t-test",
                statistic_value=4.2,
                p_value=0.002,
                sample_size=90
            )
        ),
        
        # Evidence for claim_003 (correlation only, not causation)
        EvidenceInput(
            evidence_id="ev_003",
            evidence_type=EvidenceType.CORRELATION_ANALYSIS,
            description="Correlation between campaign exposure and sales",
            related_claim_ids=["claim_003"],
            correlation=CorrelationEvidence(
                variable_1="campaign_exposure",
                variable_2="sales",
                correlation_coefficient=0.62,
                p_value=0.01,
                sample_size=500
            )
        ),
        
        # Evidence for claim_005
        EvidenceInput(
            evidence_id="ev_005",
            evidence_type=EvidenceType.CORRELATION_ANALYSIS,
            description="Correlation analysis: satisfaction vs purchase frequency",
            related_claim_ids=["claim_005"],
            correlation=CorrelationEvidence(
                variable_1="satisfaction_score",
                variable_2="purchase_frequency",
                correlation_coefficient=0.71,
                p_value=0.001,
                sample_size=1000
            )
        ),
    ]
    
    # Create validation request
    request = ValidationRequest(
        claims=claims,
        evidence=evidence,
        dataset_description="Customer data from Q4 2023",
        sample_size=10234,
        data_collection_method="CRM and transaction records",
        request_id="example-run-001"
    )
    
    # Run validation
    print("\nRunning validation...")
    result = agent.validate(request)
    
    # Display results
    print("\n" + "=" * 60)
    print("VALIDATION RESULTS")
    print("=" * 60)
    
    print(f"\nOverall Assessment:")
    print(f"  {result.overall_assessment}")
    
    print(f"\nValidation Summary:")
    print(f"  Total Claims: {result.validation_table.total_claims}")
    print(f"  Supported: {result.validation_table.supported_claims}")
    print(f"  Unsupported: {result.validation_table.unsupported_claims}")
    print(f"  Flagged: {result.validation_table.flagged_claims}")
    
    print("\n" + "-" * 60)
    print("CLAIM-BY-CLAIM RESULTS")
    print("-" * 60)
    
    for claim_result in result.claim_results:
        print(f"\n[{claim_result.claim_id}]")
        print(f"  Claim: {claim_result.claim_text[:70]}...")
        print(f"  Type: {claim_result.detected_claim_type.value}")
        print(f"  Supported: {claim_result.is_supported}")
        print(f"  Support Level: {claim_result.assessment.support_level.value}")
        print(f"  Confidence: {claim_result.assessment.confidence.value}")
        
        if claim_result.flags:
            print(f"  Flags:")
            for flag in claim_result.flags:
                print(f"    - [{flag.severity.upper()}] {flag.flag_type.value}: {flag.message}")
        
        if claim_result.suggested_revision:
            print(f"  Suggested Revision: {claim_result.suggested_revision[:100]}...")
    
    print("\n" + "-" * 60)
    print("CRITICAL ISSUES")
    print("-" * 60)
    
    if result.critical_issues:
        for issue in result.critical_issues:
            print(f"  - {issue}")
    else:
        print("  No critical issues found.")
    
    print("\n" + "-" * 60)
    print("RECOMMENDATIONS")
    print("-" * 60)
    
    for rec in result.recommendations:
        print(f"  - {rec}")
    
    print("\n" + "-" * 60)
    print("EVIDENCE SUMMARY")
    print("-" * 60)
    
    print(f"  Total Evidence Pieces: {result.evidence_summary.total_evidence_pieces}")
    print(f"  Utilization Rate: {result.evidence_summary.evidence_utilization:.1%}")
    if result.evidence_summary.unused_evidence_ids:
        print(f"  Unused Evidence: {result.evidence_summary.unused_evidence_ids}")
    
    print("\n" + "=" * 60)
    print("METADATA")
    print("=" * 60)
    print(f"  Validation ID: {result.metadata.validation_id}")
    print(f"  Duration: {result.metadata.duration_seconds:.3f}s")
    print(f"  Agent Version: {result.metadata.agent_version}")
    
    # Optionally save full JSON result
    # with open("validation_result.json", "w") as f:
    #     f.write(result.model_dump_json(indent=2))
    
    print("\n✓ Example completed successfully!")
    return result


if __name__ == "__main__":
    main()
