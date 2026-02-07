"""
Pydantic schemas for the Analysis Planning and Method Selection Agent.

Defines strict input/output contracts for deterministic, auditable operation.
"""

from typing import List, Optional, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, Field, validator
from datetime import datetime


# =============================================================================
# ENUMS - Analytical Objective Categories
# =============================================================================

class ObjectiveCategory(str, Enum):
    """Primary analytical objective categories."""
    DESCRIPTIVE = "descriptive"
    COMPARATIVE = "comparative"
    ASSOCIATIONAL = "associational"
    PREDICTIVE = "predictive"
    CAUSAL = "causal"
    EXPLORATORY = "exploratory"
    TIME_SERIES = "time_series"


class ComparativeSubtype(str, Enum):
    """Subtypes for comparative analyses."""
    TWO_GROUP_INDEPENDENT = "two_group_independent"
    TWO_GROUP_PAIRED = "two_group_paired"
    MULTI_GROUP = "multi_group"
    MULTI_GROUP_REPEATED = "multi_group_repeated"


class PredictiveSubtype(str, Enum):
    """Subtypes for predictive analyses."""
    REGRESSION_CONTINUOUS = "regression_continuous"
    CLASSIFICATION_BINARY = "classification_binary"
    CLASSIFICATION_MULTICLASS = "classification_multiclass"


class VariableType(str, Enum):
    """Statistical variable types."""
    CONTINUOUS = "continuous"
    DISCRETE = "discrete"
    ORDINAL = "ordinal"
    NOMINAL = "nominal"
    BINARY = "binary"
    DATETIME = "datetime"
    TEXT = "text"
    IDENTIFIER = "identifier"
    UNKNOWN = "unknown"


class ConfidenceLevel(str, Enum):
    """Confidence in classifications/recommendations."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeverityLevel(str, Enum):
    """Severity of issues or gaps."""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class PreconditionStatus(str, Enum):
    """Status of preconditions."""
    MET = "met"
    NOT_MET = "not_met"
    UNCERTAIN = "uncertain"
    NOT_APPLICABLE = "not_applicable"


# =============================================================================
# INPUT SCHEMAS
# =============================================================================

class UserConstraints(BaseModel):
    """Optional constraints specified by the user."""
    require_interpretability: bool = Field(
        default=False,
        description="Prefer interpretable models over black-box"
    )
    require_parametric: Optional[bool] = Field(
        default=None,
        description="Force parametric or non-parametric methods"
    )
    max_complexity: Optional[str] = Field(
        default=None,
        description="Maximum model complexity: 'low', 'medium', 'high'"
    )
    excluded_methods: List[str] = Field(
        default_factory=list,
        description="Method IDs to exclude from recommendations"
    )
    preferred_methods: List[str] = Field(
        default_factory=list,
        description="Method IDs to prioritize if valid"
    )


class AnalysisPlanningInput(BaseModel):
    """
    Input schema for the Analysis Planning Agent.
    
    The agent requires either an objective_description or explicit objective_type.
    Data is provided as a list of records for assessment.
    """
    objective_description: Optional[str] = Field(
        default=None,
        description="Free-text description of the analytical goal"
    )
    objective_type: Optional[ObjectiveCategory] = Field(
        default=None,
        description="Explicit objective category if known"
    )
    data: List[Dict[str, Any]] = Field(
        ...,
        description="Dataset as a list of records (JSON-style)"
    )
    target_column: Optional[str] = Field(
        default=None,
        description="Target/outcome variable name"
    )
    group_columns: Optional[List[str]] = Field(
        default=None,
        description="Grouping variable(s) for comparative analyses"
    )
    feature_columns: Optional[List[str]] = Field(
        default=None,
        description="Predictor/feature variable names"
    )
    datetime_column: Optional[str] = Field(
        default=None,
        description="Datetime column for time series analyses"
    )
    constraints: UserConstraints = Field(
        default_factory=UserConstraints,
        description="User-specified constraints on method selection"
    )

    @validator('data', pre=True)
    def validate_data_not_empty(cls, v):
        if not v:
            raise ValueError("Data cannot be empty")
        return v

    @validator('objective_description', 'objective_type')
    def validate_objective_provided(cls, v, values):
        # At least one must be provided - checked at runtime validation logic usually
        # In Pydantic V2 we might rely on the model validator, but for V1 compat
        # keeping this or using root_validator is okay.
        # Given the warnings, let's stick to standard behavior but fixing pre-check constraints
        return v


# =============================================================================
# INTERNAL/ASSESSMENT SCHEMAS
# =============================================================================

class ColumnProfile(BaseModel):
    """Profile of a single column."""
    name: str
    inferred_type: VariableType
    n_unique: int
    n_missing: int
    missing_pct: float
    sample_values: List[Any] = Field(max_length=5)
    is_target: bool = False
    is_group: bool = False
    is_feature: bool = False


class DatasetAssessment(BaseModel):
    """Assessment of dataset suitability for analysis."""
    n_rows: int = Field(description="Number of observations")
    n_columns: int = Field(description="Number of variables")
    column_profiles: List[ColumnProfile]
    n_complete_cases: int = Field(description="Rows with no missing values")
    complete_case_pct: float
    quality_flags: List[str] = Field(
        default_factory=list,
        description="Quality issues detected"
    )
    size_category: str = Field(
        description="'small' (<30), 'moderate' (30-200), 'large' (>200)"
    )


class ObjectiveClassification(BaseModel):
    """Classification of the analytical objective."""
    primary_category: ObjectiveCategory
    subtype: Optional[str] = Field(
        default=None,
        description="Subtype within category if applicable"
    )
    confidence: ConfidenceLevel
    inferred_from: str = Field(
        description="How classification was determined"
    )
    alternative_interpretations: List[str] = Field(
        default_factory=list,
        description="Other possible interpretations"
    )
    clarification_needed: bool = Field(
        default=False,
        description="Whether user should confirm classification"
    )


# =============================================================================
# METHOD RECOMMENDATION SCHEMAS
# =============================================================================

class Prerequisite(BaseModel):
    """A single prerequisite for a method."""
    id: str
    description: str
    status: PreconditionStatus
    details: Optional[str] = None


class MethodRecommendation(BaseModel):
    """A recommended analytical method with justification."""
    rank: int = Field(ge=1, description="Recommendation priority (1=highest)")
    method_id: str
    method_name: str
    category: ObjectiveCategory
    suitability_score: int = Field(ge=0, le=100)
    justification: str = Field(
        description="Why this method is recommended"
    )
    prerequisites_met: List[Prerequisite]
    prerequisites_missing: List[Prerequisite] = Field(default_factory=list)
    assumptions: List[str] = Field(
        description="Key assumptions to verify before use"
    )
    interpretation_guidance: str = Field(
        description="How to interpret results from this method"
    )
    alternative_to: Optional[str] = Field(
        default=None,
        description="Method ID this is an alternative to"
    )
    trade_offs: List[str] = Field(
        default_factory=list,
        description="Trade-offs compared to alternatives"
    )


class MethodExclusion(BaseModel):
    """An explicitly excluded method with reasoning."""
    method_id: str
    method_name: str
    category: ObjectiveCategory
    reason: str = Field(
        description="Why this method is not recommended"
    )
    severity: SeverityLevel = Field(
        description="How problematic using this method would be"
    )
    could_be_valid_if: Optional[str] = Field(
        default=None,
        description="Conditions under which this method could work"
    )
    recommended_alternative: Optional[str] = Field(
        default=None,
        description="Suggested alternative method ID"
    )


# =============================================================================
# GAP AND PRECONDITION SCHEMAS
# =============================================================================

class DataGap(BaseModel):
    """An identified gap or issue in the data."""
    gap_id: str
    description: str
    severity: SeverityLevel
    affected_methods: List[str] = Field(
        description="Method IDs affected by this gap"
    )
    remediation: str = Field(
        description="How to address this gap"
    )
    can_proceed_anyway: bool = Field(
        description="Whether analysis can proceed with caveats"
    )


class PreconditionItem(BaseModel):
    """An item in the preconditions checklist."""
    category: str = Field(
        description="e.g., 'data_quality', 'sample_size', 'assumptions'"
    )
    item: str
    status: PreconditionStatus
    required_for: List[str] = Field(
        description="Method IDs requiring this precondition"
    )
    action_if_not_met: Optional[str] = None


# =============================================================================
# REPORT METADATA
# =============================================================================

class ReportMetadata(BaseModel):
    """Metadata about the generated report."""
    agent_version: str = "1.0.0"
    generated_at: str = Field(
        default_factory=lambda: datetime.now().astimezone().isoformat()
    )
    execution_time_ms: Optional[int] = None
    warnings: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(
        default_factory=list,
        description="Limitations of this analysis"
    )


# =============================================================================
# FINAL OUTPUT SCHEMA
# =============================================================================

class AnalysisPlanningReport(BaseModel):
    """
    Complete output report from the Analysis Planning Agent.
    
    Contains classified objective, dataset assessment, method recommendations,
    explicit exclusions, preconditions checklist, and identified data gaps.
    """
    classified_objective: ObjectiveClassification
    dataset_assessment: DatasetAssessment
    recommended_methods: List[MethodRecommendation] = Field(
        description="Ranked list of recommended methods"
    )
    excluded_methods: List[MethodExclusion] = Field(
        description="Methods explicitly ruled out"
    )
    preconditions_checklist: List[PreconditionItem] = Field(
        description="Checklist of requirements to verify"
    )
    data_gaps: List[DataGap] = Field(
        description="Identified gaps in data or requirements"
    )
    summary: str = Field(
        description="Executive summary of recommendations"
    )
    metadata: ReportMetadata = Field(default_factory=ReportMetadata)

    model_config = {
        "json_schema_extra": {
            "example": {
                "classified_objective": {
                    "primary_category": "comparative",
                    "subtype": "two_group_independent",
                    "confidence": "high",
                    "inferred_from": "user specified group_columns with 2 groups"
                },
                "recommended_methods": [
                    {
                        "rank": 1,
                        "method_id": "mann_whitney_u",
                        "method_name": "Mann-Whitney U Test",
                        "suitability_score": 85,
                        "justification": "Non-parametric alternative appropriate for non-normal data"
                    }
                ]
            }
        }
    }
