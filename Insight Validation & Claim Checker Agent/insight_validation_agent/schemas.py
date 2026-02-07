"""
Pydantic Schemas for Insight Validation and Claim Checker Agent

Defines strict input and output schemas for deterministic, 
reproducible claim validation and evidence assessment.

All schemas are immutable (frozen) to prevent accidental modification.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict, field_validator
import hashlib


# =============================================================================
# Enums
# =============================================================================

class ClaimType(str, Enum):
    """Classification of analytical claims."""
    DESCRIPTIVE = "descriptive"          # Describes what is in the data
    COMPARATIVE = "comparative"          # Compares groups or time periods
    CORRELATIONAL = "correlational"      # Suggests association between variables
    CAUSAL = "causal"                    # Implies cause-effect relationship
    PREDICTIVE = "predictive"            # Makes predictions about future/unseen
    PRESCRIPTIVE = "prescriptive"        # Recommends actions based on data


class SupportLevel(str, Enum):
    """Level of support for a claim based on evidence."""
    STRONGLY_SUPPORTED = "strongly_supported"
    MODERATELY_SUPPORTED = "moderately_supported"  
    WEAKLY_SUPPORTED = "weakly_supported"
    UNSUPPORTED = "unsupported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class CausalityLevel(str, Enum):
    """Distinguishes correlation from causation claims."""
    NO_RELATIONSHIP = "no_relationship"
    CORRELATION_ONLY = "correlation_only"
    POTENTIAL_CAUSATION = "potential_causation"  # Some evidence but not conclusive
    ESTABLISHED_CAUSATION = "established_causation"  # Requires experimental design
    UNVERIFIABLE = "unverifiable"  # Cannot be determined from data


class ConfidenceLevel(str, Enum):
    """Confidence in the validation assessment itself."""
    HIGH = "high"          # Clear evidence, straightforward evaluation
    MEDIUM = "medium"      # Some ambiguity or limited evidence
    LOW = "low"            # Significant uncertainty in assessment
    UNABLE = "unable"      # Cannot determine with available data


class FlagType(str, Enum):
    """Types of flags that can be raised during validation."""
    UNSUPPORTED_CLAIM = "unsupported_claim"
    OVERSTATED_CLAIM = "overstated_claim"
    CORRELATION_AS_CAUSATION = "correlation_as_causation"
    CHERRY_PICKING = "cherry_picking"
    MISSING_CONTEXT = "missing_context"
    SAMPLE_SIZE_CONCERN = "sample_size_concern"
    STATISTICAL_MISINTERPRETATION = "statistical_misinterpretation"
    ECOLOGICAL_FALLACY = "ecological_fallacy"
    SELECTION_BIAS = "selection_bias"
    CONFOUNDING_IGNORED = "confounding_ignored"
    GENERALIZATION_ERROR = "generalization_error"
    TEMPORAL_AMBIGUITY = "temporal_ambiguity"


class EvidenceType(str, Enum):
    """Types of evidence that can support claims."""
    STATISTICAL_TEST = "statistical_test"
    DESCRIPTIVE_STATISTIC = "descriptive_statistic"
    DISTRIBUTION_ANALYSIS = "distribution_analysis"
    CORRELATION_ANALYSIS = "correlation_analysis"
    REGRESSION_RESULT = "regression_result"
    AGGREGATION = "aggregation"
    VISUALIZATION = "visualization"
    SAMPLE_OBSERVATION = "sample_observation"
    EXTERNAL_REFERENCE = "external_reference"


# =============================================================================
# Input Schemas
# =============================================================================

class ClaimInput(BaseModel):
    """A single analytical claim to be validated."""
    model_config = ConfigDict(frozen=True)
    
    claim_id: str = Field(
        description="Unique identifier for this claim"
    )
    claim_text: str = Field(
        description="The exact text of the analytical claim",
        min_length=10,
        max_length=2000
    )
    claim_type: Optional[ClaimType] = Field(
        default=None,
        description="Classification of claim type (auto-detected if not provided)"
    )
    source: Optional[str] = Field(
        default=None,
        description="Source of the claim (e.g., report section, analysis step)"
    )
    context: Optional[str] = Field(
        default=None,
        description="Additional context around the claim"
    )
    variables_mentioned: Optional[List[str]] = Field(
        default=None,
        description="Variables referenced in the claim"
    )
    quantifiers: Optional[List[str]] = Field(
        default=None,
        description="Quantitative assertions (e.g., '50%', 'doubled', 'significant')"
    )


class StatisticalEvidence(BaseModel):
    """Statistical test result as evidence."""
    model_config = ConfigDict(frozen=True)
    
    test_name: str = Field(description="Name of statistical test")
    statistic_value: float = Field(description="Test statistic value")
    p_value: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="P-value if applicable"
    )
    effect_size: Optional[float] = Field(
        default=None,
        description="Effect size measure if available"
    )
    confidence_interval: Optional[tuple] = Field(
        default=None,
        description="Confidence interval bounds"
    )
    sample_size: Optional[int] = Field(
        default=None,
        ge=1,
        description="Sample size used"
    )
    alpha_level: float = Field(
        default=0.05,
        ge=0.001,
        le=0.1,
        description="Significance level used"
    )


class DescriptiveEvidence(BaseModel):
    """Descriptive statistics as evidence."""
    model_config = ConfigDict(frozen=True)
    
    metric_name: str = Field(description="Name of the metric")
    value: Union[float, int, str] = Field(description="Metric value")
    unit: Optional[str] = Field(default=None, description="Unit of measurement")
    scope: Optional[str] = Field(
        default=None,
        description="Scope of the metric (e.g., 'all customers', 'Q1 2023')"
    )
    comparison_value: Optional[Union[float, int]] = Field(
        default=None,
        description="Comparison value if claim involves comparison"
    )
    comparison_scope: Optional[str] = Field(
        default=None,
        description="Scope of comparison value"
    )


class CorrelationEvidence(BaseModel):
    """Correlation analysis as evidence."""
    model_config = ConfigDict(frozen=True)
    
    variable_1: str = Field(description="First variable in correlation")
    variable_2: str = Field(description="Second variable in correlation")
    correlation_coefficient: float = Field(
        ge=-1.0,
        le=1.0,
        description="Correlation coefficient"
    )
    correlation_type: str = Field(
        default="pearson",
        description="Type of correlation (pearson, spearman, kendall)"
    )
    p_value: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="P-value for correlation"
    )
    sample_size: Optional[int] = Field(
        default=None,
        ge=2,
        description="Sample size"
    )


class AggregationEvidence(BaseModel):
    """Aggregated data as evidence."""
    model_config = ConfigDict(frozen=True)
    
    aggregation_type: str = Field(
        description="Type of aggregation (sum, mean, count, etc.)"
    )
    grouping_variables: List[str] = Field(
        default_factory=list,
        description="Variables used for grouping"
    )
    result_summary: Dict[str, Any] = Field(
        description="Summary of aggregation results"
    )
    total_records: Optional[int] = Field(
        default=None,
        description="Total records aggregated"
    )


class EvidenceInput(BaseModel):
    """Container for evidence supporting or contradicting claims."""
    model_config = ConfigDict(frozen=True)
    
    evidence_id: str = Field(description="Unique identifier for this evidence")
    evidence_type: EvidenceType = Field(description="Type of evidence")
    description: str = Field(
        description="Human-readable description of the evidence"
    )
    related_claim_ids: List[str] = Field(
        default_factory=list,
        description="Claim IDs this evidence is relevant to"
    )
    
    # Specific evidence types (one should be populated)
    statistical: Optional[StatisticalEvidence] = Field(
        default=None,
        description="Statistical test evidence"
    )
    descriptive: Optional[DescriptiveEvidence] = Field(
        default=None,
        description="Descriptive statistic evidence"
    )
    correlation: Optional[CorrelationEvidence] = Field(
        default=None,
        description="Correlation evidence"
    )
    aggregation: Optional[AggregationEvidence] = Field(
        default=None,
        description="Aggregation evidence"
    )
    
    # Raw evidence for flexibility
    raw_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Raw evidence data if structured types don't fit"
    )
    
    # Metadata
    source: Optional[str] = Field(
        default=None,
        description="Source of this evidence"
    )
    reliability_notes: Optional[str] = Field(
        default=None,
        description="Notes on evidence reliability"
    )


class ValidationConfig(BaseModel):
    """Configuration for validation operations."""
    model_config = ConfigDict(frozen=True)
    
    # Validation behavior
    strict_mode: bool = Field(
        default=True,
        description="If True, requires explicit evidence; if False, allows inference"
    )
    require_statistical_significance: bool = Field(
        default=True,
        description="Require p-value < alpha for statistical claims"
    )
    default_alpha: float = Field(
        default=0.05,
        ge=0.001,
        le=0.1,
        description="Default significance level"
    )
    min_sample_size_warning: int = Field(
        default=30,
        ge=5,
        le=1000,
        description="Sample size below this triggers a warning"
    )
    
    # Correlation thresholds
    weak_correlation_threshold: float = Field(
        default=0.3,
        ge=0.0,
        le=1.0,
        description="Threshold for weak correlation"
    )
    strong_correlation_threshold: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Threshold for strong correlation"
    )
    
    # Claim classification
    auto_detect_claim_type: bool = Field(
        default=True,
        description="Automatically detect claim type if not provided"
    )
    
    # Flag thresholds
    overstated_effect_multiplier: float = Field(
        default=1.5,
        ge=1.1,
        le=3.0,
        description="Effect size ratio above which claim is flagged as overstated"
    )
    
    # Output options
    include_evidence_summaries: bool = Field(
        default=True,
        description="Include detailed evidence summaries in output"
    )
    max_evidence_per_claim: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum evidence items to include per claim"
    )


class ValidationRequest(BaseModel):
    """Input schema for validation requests."""
    model_config = ConfigDict(frozen=True)
    
    claims: List[ClaimInput] = Field(
        description="List of claims to validate",
        min_length=1
    )
    evidence: List[EvidenceInput] = Field(
        default_factory=list,
        description="Available evidence to evaluate claims against"
    )
    
    # Optional dataset metadata
    dataset_description: Optional[str] = Field(
        default=None,
        description="Description of the dataset claims are based on"
    )
    sample_size: Optional[int] = Field(
        default=None,
        ge=1,
        description="Total sample size of the dataset"
    )
    data_collection_method: Optional[str] = Field(
        default=None,
        description="How data was collected (e.g., 'survey', 'experiment', 'observational')"
    )
    time_period: Optional[str] = Field(
        default=None,
        description="Time period the data covers"
    )
    population: Optional[str] = Field(
        default=None,
        description="Population the data represents"
    )
    
    # Configuration
    config: ValidationConfig = Field(
        default_factory=ValidationConfig,
        description="Validation configuration"
    )
    
    # Metadata
    request_id: Optional[str] = Field(
        default=None,
        description="Optional unique identifier for this request"
    )


# =============================================================================
# Output Schemas - Individual Results
# =============================================================================

class EvidenceMapping(BaseModel):
    """Maps evidence to a specific claim."""
    model_config = ConfigDict(frozen=True)
    
    evidence_id: str = Field(description="ID of the evidence")
    evidence_type: EvidenceType = Field(description="Type of evidence")
    relevance_score: float = Field(
        ge=0.0,
        le=1.0,
        description="How relevant this evidence is to the claim (0-1)"
    )
    supports_claim: bool = Field(
        description="True if evidence supports claim, False if contradicts"
    )
    interpretation: str = Field(
        description="How this evidence relates to the claim"
    )


class EvidenceStrength(BaseModel):
    """Assessment of evidence strength for a claim."""
    model_config = ConfigDict(frozen=True)
    
    total_evidence_pieces: int = Field(
        ge=0,
        description="Total pieces of evidence considered"
    )
    supporting_evidence: int = Field(
        ge=0,
        description="Number of supporting evidence pieces"
    )
    contradicting_evidence: int = Field(
        ge=0,
        description="Number of contradicting evidence pieces"
    )
    neutral_evidence: int = Field(
        ge=0,
        description="Number of neutral/irrelevant evidence pieces"
    )
    strongest_support: Optional[str] = Field(
        default=None,
        description="Description of strongest supporting evidence"
    )
    strongest_contradiction: Optional[str] = Field(
        default=None,
        description="Description of strongest contradicting evidence"
    )
    overall_weight: float = Field(
        ge=-1.0,
        le=1.0,
        description="Net evidence weight (-1 to 1)"
    )


class ClaimFlag(BaseModel):
    """A flag raised during claim validation."""
    model_config = ConfigDict(frozen=True)
    
    flag_type: FlagType = Field(description="Type of flag")
    severity: str = Field(
        description="Severity level: info, warning, error"
    )
    message: str = Field(description="Detailed explanation of the flag")
    recommendation: Optional[str] = Field(
        default=None,
        description="Suggested action to address the flag"
    )


class SupportAssessment(BaseModel):
    """Detailed assessment of claim support."""
    model_config = ConfigDict(frozen=True)
    
    support_level: SupportLevel = Field(
        description="Overall level of support for the claim"
    )
    causality_assessment: CausalityLevel = Field(
        description="Assessment of any causal claims"
    )
    confidence: ConfidenceLevel = Field(
        description="Confidence in this assessment"
    )
    rationale: str = Field(
        description="Detailed explanation of the assessment"
    )
    caveats: List[str] = Field(
        default_factory=list,
        description="Important caveats or limitations"
    )
    alternative_interpretations: List[str] = Field(
        default_factory=list,
        description="Alternative ways to interpret the evidence"
    )


class ClaimValidationResult(BaseModel):
    """Complete validation result for a single claim."""
    model_config = ConfigDict(frozen=True)
    
    claim_id: str = Field(description="ID of the validated claim")
    claim_text: str = Field(description="Original claim text")
    detected_claim_type: ClaimType = Field(
        description="Detected or provided claim type"
    )
    
    # Evidence analysis
    evidence_mappings: List[EvidenceMapping] = Field(
        default_factory=list,
        description="How evidence maps to this claim"
    )
    evidence_strength: EvidenceStrength = Field(
        description="Assessment of evidence strength"
    )
    
    # Support assessment
    assessment: SupportAssessment = Field(
        description="Detailed support assessment"
    )
    
    # Flags
    flags: List[ClaimFlag] = Field(
        default_factory=list,
        description="Flags raised during validation"
    )
    
    # Summary
    is_supported: bool = Field(
        description="Simple boolean: is this claim adequately supported?"
    )
    requires_revision: bool = Field(
        description="Should this claim be revised or removed?"
    )
    suggested_revision: Optional[str] = Field(
        default=None,
        description="Suggested revised wording if applicable"
    )


# =============================================================================
# Output Schemas - Aggregated Reports
# =============================================================================

class ClaimValidationTable(BaseModel):
    """Tabular summary of all claim validations."""
    model_config = ConfigDict(frozen=True)
    
    total_claims: int = Field(ge=0, description="Total claims validated")
    supported_claims: int = Field(ge=0, description="Claims with support")
    unsupported_claims: int = Field(ge=0, description="Claims lacking support")
    flagged_claims: int = Field(ge=0, description="Claims with flags raised")
    
    by_claim_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of claims by type"
    )
    by_support_level: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of claims by support level"
    )
    by_flag_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of flags by type"
    )
    
    # Quick reference rows
    rows: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Tabular rows for easy display"
    )


class EvidenceSummary(BaseModel):
    """Summary of all evidence used in validation."""
    model_config = ConfigDict(frozen=True)
    
    total_evidence_pieces: int = Field(
        ge=0,
        description="Total evidence pieces provided"
    )
    evidence_by_type: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of evidence by type"
    )
    evidence_utilization: float = Field(
        ge=0.0,
        le=1.0,
        description="Fraction of evidence that was relevant to claims"
    )
    unused_evidence_ids: List[str] = Field(
        default_factory=list,
        description="Evidence that wasn't matched to any claim"
    )
    evidence_quality_notes: List[str] = Field(
        default_factory=list,
        description="Notes on evidence quality or gaps"
    )


class ValidationMetadata(BaseModel):
    """Metadata for reproducibility and tracing."""
    model_config = ConfigDict(frozen=True)
    
    validation_id: str = Field(description="Unique validation identifier")
    request_id: Optional[str] = Field(
        default=None,
        description="Original request ID if provided"
    )
    validation_start_utc: datetime = Field(
        description="Validation start time (UTC)"
    )
    validation_end_utc: datetime = Field(
        description="Validation end time (UTC)"
    )
    duration_seconds: float = Field(
        ge=0,
        description="Total validation duration"
    )
    agent_version: str = Field(description="Agent version")
    config_used: Dict[str, Any] = Field(
        default_factory=dict,
        description="Configuration used for this validation"
    )
    input_hash: str = Field(
        description="SHA256 hash of input for verification"
    )


class ValidationReport(BaseModel):
    """Complete validation report containing all results and metadata."""
    model_config = ConfigDict(frozen=True)
    
    # Metadata
    metadata: ValidationMetadata = Field(description="Validation metadata")
    
    # Individual claim results
    claim_results: List[ClaimValidationResult] = Field(
        description="Validation results for each claim"
    )
    
    # Aggregated summaries
    validation_table: ClaimValidationTable = Field(
        description="Tabular summary of validations"
    )
    evidence_summary: EvidenceSummary = Field(
        description="Summary of evidence analysis"
    )
    
    # Overall assessment
    overall_assessment: str = Field(
        description="Overall assessment of the claims set"
    )
    critical_issues: List[str] = Field(
        default_factory=list,
        description="Most critical issues found"
    )
    recommendations: List[str] = Field(
        default_factory=list,
        description="Key recommendations"
    )
    
    # Explicit assumptions and limitations
    assumptions: List[str] = Field(
        default_factory=list,
        description="Assumptions made during validation"
    )
    limitations: List[str] = Field(
        default_factory=list,
        description="Limitations of this validation"
    )
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize result to JSON string."""
        return self.model_dump_json(indent=indent)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return self.model_dump()
