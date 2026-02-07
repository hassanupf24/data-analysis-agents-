"""
Pydantic Schemas for EDA Narrator Agent

Defines strict input and output schemas for deterministic,
reproducible exploratory data analysis.

All schemas are immutable (frozen) to prevent accidental modification.
Every output includes references to source statistics.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, ConfigDict, field_validator
import hashlib


# =============================================================================
# Enums
# =============================================================================

class CorrelationMethod(str, Enum):
    """Supported correlation methods."""
    PEARSON = "pearson"       # Linear correlation (parametric)
    SPEARMAN = "spearman"     # Rank correlation (non-parametric)
    KENDALL = "kendall"       # Kendall tau (non-parametric, robust)


class NormalityTest(str, Enum):
    """Supported normality tests."""
    SHAPIRO = "shapiro"           # Shapiro-Wilk (best for n < 5000)
    DAGOSTINO = "dagostino"       # D'Agostino-Pearson (better for larger n)
    JARQUE_BERA = "jarque_bera"   # Jarque-Bera (based on skewness/kurtosis)


class FileFormat(str, Enum):
    """Supported file formats for input data."""
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    PARQUET = "parquet"


class SkewnessCategory(str, Enum):
    """Categories for skewness interpretation."""
    HIGHLY_NEGATIVE = "highly_negative"   # skewness < -1
    MODERATELY_NEGATIVE = "moderately_negative"  # -1 <= skewness < -0.5
    APPROXIMATELY_SYMMETRIC = "approximately_symmetric"  # -0.5 <= skewness <= 0.5
    MODERATELY_POSITIVE = "moderately_positive"  # 0.5 < skewness <= 1
    HIGHLY_POSITIVE = "highly_positive"   # skewness > 1


class KurtosisCategory(str, Enum):
    """Categories for kurtosis interpretation (excess kurtosis)."""
    PLATYKURTIC = "platykurtic"     # kurtosis < -1 (lighter tails than normal)
    MESOKURTIC = "mesokurtic"       # -1 <= kurtosis <= 1 (similar to normal)
    LEPTOKURTIC = "leptokurtic"     # kurtosis > 1 (heavier tails than normal)


class InterpretationConfidence(str, Enum):
    """Confidence level for interpretations."""
    HIGH = "high"       # Strong statistical evidence
    MEDIUM = "medium"   # Moderate evidence
    LOW = "low"         # Weak evidence, interpretation uncertain


# =============================================================================
# Input Schemas
# =============================================================================

class EDAConfig(BaseModel):
    """Configuration for EDA operations."""
    model_config = ConfigDict(frozen=True)
    
    # Feature flags
    compute_descriptive: bool = Field(
        default=True,
        description="Compute descriptive statistics (mean, median, std, etc.)"
    )
    compute_distribution: bool = Field(
        default=True,
        description="Compute distribution diagnostics (normality, skewness, kurtosis)"
    )
    compute_correlation: bool = Field(
        default=True,
        description="Compute correlation analysis for numeric columns"
    )
    
    # Correlation configuration
    correlation_method: CorrelationMethod = Field(
        default=CorrelationMethod.PEARSON,
        description="Method for computing correlations"
    )
    correlation_threshold_strong: float = Field(
        default=0.7,
        ge=0.5,
        le=0.95,
        description="Threshold for 'strong' correlation (absolute value)"
    )
    correlation_threshold_moderate: float = Field(
        default=0.4,
        ge=0.2,
        le=0.7,
        description="Threshold for 'moderate' correlation (absolute value)"
    )
    
    # Normality test configuration
    normality_test: NormalityTest = Field(
        default=NormalityTest.SHAPIRO,
        description="Statistical test for normality assessment"
    )
    normality_alpha: float = Field(
        default=0.05,
        ge=0.001,
        le=0.1,
        description="Significance level for normality test"
    )
    
    # Percentiles to compute
    percentiles: List[float] = Field(
        default=[0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99],
        description="Percentiles to compute for numeric columns"
    )
    
    # Column filtering
    include_columns: Optional[List[str]] = Field(
        default=None,
        description="Specific columns to analyze (None = all columns)"
    )
    exclude_columns: Optional[List[str]] = Field(
        default=None,
        description="Columns to exclude from analysis"
    )
    
    # Performance limits
    max_unique_for_categorical: int = Field(
        default=50,
        ge=5,
        le=500,
        description="Max unique values to treat column as categorical"
    )
    min_numeric_for_correlation: int = Field(
        default=2,
        ge=2,
        description="Minimum numeric columns required for correlation analysis"
    )
    max_sample_size_normality: int = Field(
        default=5000,
        ge=100,
        le=100000,
        description="Maximum sample size for normality tests"
    )
    
    @field_validator("percentiles")
    @classmethod
    def validate_percentiles(cls, v):
        """Validate percentile values are in valid range."""
        for p in v:
            if not 0 <= p <= 1:
                raise ValueError(f"Percentile must be between 0 and 1, got {p}")
        return sorted(set(v))


class EDARequest(BaseModel):
    """Input schema for EDA requests."""
    model_config = ConfigDict(frozen=True)
    
    # Data source (one of these must be provided)
    file_path: Optional[str] = Field(
        default=None,
        description="Path to the data file"
    )
    data_frame: Optional[Any] = Field(
        default=None,
        description="Pandas DataFrame object (for in-memory data)",
        exclude=True  # Not serialized
    )
    
    # File parsing options
    file_format: Optional[FileFormat] = Field(
        default=None,
        description="File format (auto-detected if not specified)"
    )
    delimiter: str = Field(
        default=",",
        description="Delimiter for CSV files"
    )
    encoding: str = Field(
        default="utf-8",
        description="File encoding"
    )
    header_row: int = Field(
        default=0,
        ge=0,
        description="Row number containing column headers (0-indexed)"
    )
    sheet_name: Optional[Union[str, int]] = Field(
        default=0,
        description="Sheet name or index for Excel files"
    )
    
    # EDA configuration
    config: EDAConfig = Field(
        default_factory=EDAConfig,
        description="EDA configuration options"
    )
    
    # Metadata
    request_id: Optional[str] = Field(
        default=None,
        description="Optional unique identifier for this request"
    )
    dataset_name: Optional[str] = Field(
        default=None,
        description="Optional name for the dataset (for reporting)"
    )
    
    def model_post_init(self, __context) -> None:
        """Validate that at least one data source exists."""
        if self.file_path is None and self.data_frame is None:
            raise ValueError("Either 'file_path' or 'data_frame' must be provided")


# =============================================================================
# Output Schemas - Descriptive Statistics
# =============================================================================

class NumericColumnStats(BaseModel):
    """Descriptive statistics for a single numeric column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    count: int = Field(ge=0, description="Non-null count")
    missing_count: int = Field(ge=0, description="Number of missing values")
    missing_percentage: float = Field(ge=0, le=100, description="Percentage missing")
    
    # Central tendency
    mean: float = Field(description="Arithmetic mean")
    median: float = Field(description="Median (50th percentile)")
    mode: Optional[float] = Field(default=None, description="Mode (most frequent value)")
    mode_count: Optional[int] = Field(default=None, description="Frequency of mode")
    
    # Spread
    std: float = Field(description="Standard deviation")
    variance: float = Field(description="Variance")
    min: float = Field(description="Minimum value")
    max: float = Field(description="Maximum value")
    range: float = Field(description="Range (max - min)")
    iqr: float = Field(description="Interquartile range (Q3 - Q1)")
    
    # Percentiles
    percentiles: Dict[str, float] = Field(
        default_factory=dict,
        description="Mapping of percentile labels to values"
    )
    
    # Shape (computed in distribution, but referenced here)
    coefficient_of_variation: Optional[float] = Field(
        default=None,
        description="CV = std/mean (relative variability)"
    )


class CategoricalColumnStats(BaseModel):
    """Descriptive statistics for a single categorical column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    count: int = Field(ge=0, description="Non-null count")
    missing_count: int = Field(ge=0, description="Number of missing values")
    missing_percentage: float = Field(ge=0, le=100, description="Percentage missing")
    
    unique_count: int = Field(ge=0, description="Number of unique values")
    top_values: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Most frequent values with counts and percentages"
    )
    entropy: Optional[float] = Field(
        default=None, 
        description="Shannon entropy (measure of diversity)"
    )


class DescriptiveStatsReport(BaseModel):
    """Complete descriptive statistics report."""
    model_config = ConfigDict(frozen=True)
    
    # Dataset overview
    total_rows: int = Field(ge=0, description="Total number of rows")
    total_columns: int = Field(ge=0, description="Total number of columns")
    numeric_column_count: int = Field(ge=0, description="Number of numeric columns")
    categorical_column_count: int = Field(ge=0, description="Number of categorical columns")
    datetime_column_count: int = Field(ge=0, description="Number of datetime columns")
    boolean_column_count: int = Field(ge=0, description="Number of boolean columns")
    
    # Memory usage
    memory_usage_bytes: int = Field(ge=0, description="Estimated memory usage")
    
    # Per-column statistics
    numeric_stats: List[NumericColumnStats] = Field(
        default_factory=list,
        description="Statistics for numeric columns"
    )
    categorical_stats: List[CategoricalColumnStats] = Field(
        default_factory=list,
        description="Statistics for categorical columns"
    )


# =============================================================================
# Output Schemas - Distribution Diagnostics
# =============================================================================

class NormalityTestResult(BaseModel):
    """Result of a normality test."""
    model_config = ConfigDict(frozen=True)
    
    test_name: NormalityTest = Field(description="Name of test performed")
    statistic: float = Field(description="Test statistic value")
    p_value: float = Field(ge=0, le=1, description="P-value")
    alpha: float = Field(ge=0, le=1, description="Significance level used")
    is_normal: bool = Field(description="Whether null hypothesis (normality) is retained")
    interpretation: str = Field(description="Evidence-based interpretation")


class DistributionDiagnostics(BaseModel):
    """Distribution diagnostics for a single numeric column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    
    # Shape metrics
    skewness: float = Field(description="Skewness coefficient")
    skewness_category: SkewnessCategory = Field(description="Skewness classification")
    kurtosis: float = Field(description="Excess kurtosis")
    kurtosis_category: KurtosisCategory = Field(description="Kurtosis classification")
    
    # Normality assessment
    normality_test: NormalityTestResult = Field(description="Normality test result")
    
    # Distribution bounds
    theoretical_bounds: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Theoretical bounds if applicable (e.g., non-negative)"
    )
    
    # Observed facts about distribution
    observed_facts: List[str] = Field(
        default_factory=list,
        description="List of observed statistical facts (no interpretation)"
    )


class DistributionReport(BaseModel):
    """Complete distribution diagnostics report."""
    model_config = ConfigDict(frozen=True)
    
    columns_analyzed: int = Field(ge=0, description="Number of columns analyzed")
    normality_test_used: NormalityTest = Field(description="Normality test method")
    alpha_level: float = Field(description="Significance level for tests")
    
    # Per-column diagnostics
    diagnostics: List[DistributionDiagnostics] = Field(
        default_factory=list,
        description="Distribution diagnostics per column"
    )
    
    # Summary statistics
    columns_approximately_normal: int = Field(
        ge=0, description="Columns passing normality test"
    )
    columns_skewed: int = Field(
        ge=0, description="Columns with significant skewness"
    )


# =============================================================================
# Output Schemas - Correlation Analysis
# =============================================================================

class CorrelationPair(BaseModel):
    """Correlation between a pair of columns."""
    model_config = ConfigDict(frozen=True)
    
    column_1: str = Field(description="First column name")
    column_2: str = Field(description="Second column name")
    correlation: float = Field(ge=-1, le=1, description="Correlation coefficient")
    abs_correlation: float = Field(ge=0, le=1, description="Absolute correlation")
    strength: str = Field(description="Correlation strength category")
    direction: str = Field(description="Direction: positive, negative, or none")
    
    # Statistical significance (if computed)
    p_value: Optional[float] = Field(default=None, description="P-value for correlation")
    is_significant: Optional[bool] = Field(
        default=None, 
        description="Whether correlation is statistically significant"
    )


class CorrelationReport(BaseModel):
    """Complete correlation analysis report."""
    model_config = ConfigDict(frozen=True)
    
    method: CorrelationMethod = Field(description="Correlation method used")
    columns_analyzed: int = Field(ge=0, description="Number of columns in analysis")
    column_names: List[str] = Field(description="Names of analyzed columns")
    
    # Full correlation matrix (as nested dict for JSON serialization)
    correlation_matrix: Dict[str, Dict[str, float]] = Field(
        description="Full correlation matrix"
    )
    
    # Notable correlations
    strong_correlations: List[CorrelationPair] = Field(
        default_factory=list,
        description="Correlations above strong threshold"
    )
    moderate_correlations: List[CorrelationPair] = Field(
        default_factory=list,
        description="Correlations between moderate and strong thresholds"
    )
    
    # Configuration used
    strong_threshold: float = Field(description="Threshold for strong correlation")
    moderate_threshold: float = Field(description="Threshold for moderate correlation")


# =============================================================================
# Output Schemas - Analytical Summary (Facts vs Interpretations)
# =============================================================================

class ObservedFact(BaseModel):
    """A single observed fact grounded in statistics."""
    model_config = ConfigDict(frozen=True)
    
    category: str = Field(description="Fact category (descriptive/distribution/correlation)")
    statement: str = Field(description="Factual statement")
    statistic_reference: str = Field(description="Reference to supporting statistic")
    statistic_value: Any = Field(description="The actual statistic value")
    column: Optional[str] = Field(default=None, description="Related column if applicable")


class Interpretation(BaseModel):
    """An interpretation based on observed facts."""
    model_config = ConfigDict(frozen=True)
    
    statement: str = Field(description="Interpretation statement")
    supporting_facts: List[str] = Field(
        description="References to facts supporting this interpretation"
    )
    confidence: InterpretationConfidence = Field(description="Confidence level")
    caveats: List[str] = Field(
        default_factory=list,
        description="Limitations or caveats for this interpretation"
    )


class Assumption(BaseModel):
    """An explicit assumption made during analysis."""
    model_config = ConfigDict(frozen=True)
    
    assumption: str = Field(description="The assumption made")
    rationale: str = Field(description="Reason for this assumption")
    impact: str = Field(description="Impact if assumption is violated")


class Limitation(BaseModel):
    """An explicit limitation of the analysis."""
    model_config = ConfigDict(frozen=True)
    
    limitation: str = Field(description="Description of the limitation")
    mitigation: Optional[str] = Field(
        default=None, 
        description="Possible mitigation if any"
    )


class AnalyticalSummary(BaseModel):
    """Summary separating observed facts from interpretations."""
    model_config = ConfigDict(frozen=True)
    
    # Dataset identity
    dataset_name: Optional[str] = Field(default=None, description="Dataset name")
    analysis_scope: str = Field(description="What was analyzed")
    
    # Observed facts (objective, verifiable)
    observed_facts: List[ObservedFact] = Field(
        default_factory=list,
        description="List of observed facts with statistic references"
    )
    
    # Interpretations (subjective, derived from facts)
    interpretations: List[Interpretation] = Field(
        default_factory=list,
        description="Interpretations based on observed facts"
    )
    
    # Explicit assumptions
    assumptions: List[Assumption] = Field(
        default_factory=list,
        description="Assumptions made during analysis"
    )
    
    # Limitations
    limitations: List[Limitation] = Field(
        default_factory=list,
        description="Limitations of this analysis"
    )
    
    # Key findings (brief, factual)
    key_findings: List[str] = Field(
        default_factory=list,
        max_length=10,
        description="Top-level key findings (max 10)"
    )


# =============================================================================
# Output Schemas - Metadata
# =============================================================================

class EDAMetadata(BaseModel):
    """Metadata for reproducibility and tracing."""
    model_config = ConfigDict(frozen=True)
    
    # Identification
    analysis_id: str = Field(description="Unique analysis identifier")
    request_id: Optional[str] = Field(
        default=None, description="Original request ID if provided"
    )
    
    # Timing
    analysis_start_utc: datetime = Field(description="Analysis start time (UTC)")
    analysis_end_utc: datetime = Field(description="Analysis end time (UTC)")
    duration_seconds: float = Field(ge=0, description="Total analysis duration")
    
    # Data source
    file_path: Optional[str] = Field(default=None, description="Source file path")
    file_format: Optional[str] = Field(default=None, description="Detected file format")
    data_hash: str = Field(description="SHA256 hash of input data for verification")
    
    # Agent info
    agent_version: str = Field(description="Agent version")
    config_used: Dict[str, Any] = Field(
        default_factory=dict, description="Configuration used for this analysis"
    )
    
    # Environment (for reproducibility)
    python_version: str = Field(description="Python version")
    pandas_version: str = Field(description="Pandas version")
    numpy_version: str = Field(description="NumPy version")
    scipy_version: str = Field(description="SciPy version")
    
    @staticmethod
    def compute_data_hash(data_bytes: bytes) -> str:
        """Compute SHA256 hash of data for reproducibility."""
        return hashlib.sha256(data_bytes).hexdigest()


# =============================================================================
# Complete EDA Result
# =============================================================================

class EDAResult(BaseModel):
    """Complete EDA result containing all reports and metadata."""
    model_config = ConfigDict(frozen=True)
    
    # Metadata
    metadata: EDAMetadata = Field(description="Analysis metadata")
    
    # Individual reports (None if check was skipped)
    descriptive_report: Optional[DescriptiveStatsReport] = Field(
        default=None, description="Descriptive statistics report"
    )
    distribution_report: Optional[DistributionReport] = Field(
        default=None, description="Distribution diagnostics report"
    )
    correlation_report: Optional[CorrelationReport] = Field(
        default=None, description="Correlation analysis report"
    )
    
    # Analytical summary
    summary: AnalyticalSummary = Field(description="Analytical summary")
    
    # Analyses performed
    analyses_performed: List[str] = Field(
        default_factory=list, description="List of analyses that were performed"
    )
    analyses_skipped: List[str] = Field(
        default_factory=list, description="List of analyses that were skipped"
    )
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize result to JSON string."""
        return self.model_dump_json(indent=indent)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return self.model_dump()
