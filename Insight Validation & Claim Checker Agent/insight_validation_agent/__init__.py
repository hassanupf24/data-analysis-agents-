"""
Insight Validation and Claim Checker Agent

An open-source, deterministic agent for validating analytical claims
against evidence from data. This agent evaluates whether claims are
supported by data, distinguishes correlation from causation, and
flags unsupported or overstated assertions.

Author: AI Systems Engineer
Version: 1.0.0
"""

from insight_validation_agent.schemas import (
    # Input schemas
    ClaimInput,
    EvidenceInput,
    ValidationConfig,
    ValidationRequest,
    StatisticalEvidence,
    CorrelationEvidence,
    DescriptiveEvidence,
    AggregationEvidence,
    # Output schemas
    EvidenceMapping,
    EvidenceStrength,
    SupportAssessment,
    ClaimValidationResult,
    ClaimValidationTable,
    EvidenceSummary,
    ValidationMetadata,
    ValidationReport,
    ClaimFlag,
    # Enums
    ClaimType,
    SupportLevel,
    CausalityLevel,
    ConfidenceLevel,
    FlagType,
    EvidenceType,
)

from insight_validation_agent.agent import (
    InsightValidationAgent,
)

__version__ = "1.0.0"

__all__ = [
    # Main agent
    "InsightValidationAgent",
    # Input schemas
    "ClaimInput",
    "EvidenceInput",
    "ValidationConfig",
    "ValidationRequest",
    "StatisticalEvidence",
    "CorrelationEvidence",
    "DescriptiveEvidence",
    "AggregationEvidence",
    # Output schemas
    "EvidenceMapping",
    "EvidenceStrength",
    "SupportAssessment",
    "ClaimValidationResult",
    "ClaimValidationTable",
    "EvidenceSummary",
    "ValidationMetadata",
    "ValidationReport",
    "ClaimFlag",
    # Enums
    "ClaimType",
    "SupportLevel",
    "CausalityLevel",
    "ConfidenceLevel",
    "FlagType",
    "EvidenceType",
    # Version
    "__version__",
]
