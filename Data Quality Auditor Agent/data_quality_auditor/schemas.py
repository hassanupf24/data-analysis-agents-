"""
Pydantic Schemas for Data Quality Auditor Agent

Defines strict input and output schemas for deterministic, 
reproducible data quality auditing.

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

class OutlierMethod(str, Enum):
    """Supported outlier detection methods."""
    IQR = "iqr"           # Interquartile Range
    ZSCORE = "zscore"     # Standard Z-Score
    MAD = "mad"           # Median Absolute Deviation


class FileFormat(str, Enum):
    """Supported file formats for input data."""
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    PARQUET = "parquet"


class DataTypeCategory(str, Enum):
    """High-level data type categories."""
    NUMERIC = "numeric"
    STRING = "string"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    CATEGORICAL = "categorical"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class SeverityLevel(str, Enum):
    """Severity levels for quality issues."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# =============================================================================
# Input Schemas
# =============================================================================

class AuditConfig(BaseModel):
    """Configuration for audit operations."""
    model_config = ConfigDict(frozen=True)
    
    # Feature flags
    check_schema: bool = Field(
        default=True,
        description="Inspect column names, data types, and structural properties"
    )
    check_missing: bool = Field(
        default=True,
        description="Quantify null values and missing data patterns"
    )
    check_duplicates: bool = Field(
        default=True,
        description="Detect duplicate rows"
    )
    check_type_consistency: bool = Field(
        default=True,
        description="Identify mixed data types within columns"
    )
    check_outliers: bool = Field(
        default=True,
        description="Detect statistical outliers in numeric columns"
    )
    
    # Outlier configuration
    outlier_method: OutlierMethod = Field(
        default=OutlierMethod.IQR,
        description="Statistical method for outlier detection"
    )
    outlier_threshold_iqr: float = Field(
        default=1.5,
        ge=0.5,
        le=5.0,
        description="IQR multiplier threshold (default: 1.5)"
    )
    outlier_threshold_zscore: float = Field(
        default=3.0,
        ge=2.0,
        le=5.0,
        description="Z-score threshold (default: 3.0)"
    )
    outlier_threshold_mad: float = Field(
        default=3.5,
        ge=2.0,
        le=6.0,
        description="MAD multiplier threshold (default: 3.5)"
    )
    
    # Missing value configuration
    treat_empty_string_as_missing: bool = Field(
        default=True,
        description="Consider empty strings as missing values"
    )
    treat_whitespace_as_missing: bool = Field(
        default=True,
        description="Consider whitespace-only strings as missing values"
    )
    
    # Duplicate configuration
    duplicate_subset: Optional[List[str]] = Field(
        default=None,
        description="Columns to consider for duplicate detection (None = all columns)"
    )
    
    # Performance limits
    max_outlier_samples: int = Field(
        default=1000,
        ge=10,
        le=100000,
        description="Maximum outlier samples to report per column"
    )
    max_duplicate_samples: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Maximum duplicate groups to report"
    )


class AuditRequest(BaseModel):
    """Input schema for audit requests."""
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
    
    # Audit configuration
    config: AuditConfig = Field(
        default_factory=AuditConfig,
        description="Audit configuration options"
    )
    
    # Metadata
    request_id: Optional[str] = Field(
        default=None,
        description="Optional unique identifier for this request"
    )
    
    @field_validator("file_path", "data_frame")
    @classmethod
    def validate_data_source(cls, v, info):
        """Ensure at least one data source is provided."""
        return v
    
    def model_post_init(self, __context) -> None:
        """Validate that at least one data source exists."""
        if self.file_path is None and self.data_frame is None:
            raise ValueError("Either 'file_path' or 'data_frame' must be provided")


# =============================================================================
# Output Schemas - Individual Reports
# =============================================================================

class ColumnSchema(BaseModel):
    """Schema information for a single column."""
    model_config = ConfigDict(frozen=True)
    
    name: str = Field(description="Column name")
    position: int = Field(ge=0, description="Column position (0-indexed)")
    pandas_dtype: str = Field(description="Pandas dtype as string")
    inferred_category: DataTypeCategory = Field(description="High-level type category")
    nullable: bool = Field(description="Whether column contains null values")
    unique_count: int = Field(ge=0, description="Number of unique values")
    sample_values: List[Any] = Field(
        default_factory=list,
        max_length=5,
        description="Sample values (up to 5)"
    )


class SchemaReport(BaseModel):
    """Report on dataset schema and structure."""
    model_config = ConfigDict(frozen=True)
    
    row_count: int = Field(ge=0, description="Total number of rows")
    column_count: int = Field(ge=0, description="Total number of columns")
    columns: List[ColumnSchema] = Field(
        default_factory=list,
        description="Schema for each column"
    )
    memory_usage_bytes: int = Field(ge=0, description="Estimated memory usage")
    index_type: str = Field(description="Type of DataFrame index")


class ColumnMissing(BaseModel):
    """Missing value statistics for a single column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    missing_count: int = Field(ge=0, description="Number of missing values")
    missing_percentage: float = Field(
        ge=0.0, le=100.0,
        description="Percentage of missing values"
    )
    missing_indices: List[int] = Field(
        default_factory=list,
        max_length=100,
        description="Sample row indices with missing values"
    )


class MissingReport(BaseModel):
    """Report on missing values across the dataset."""
    model_config = ConfigDict(frozen=True)
    
    total_cells: int = Field(ge=0, description="Total number of cells")
    total_missing: int = Field(ge=0, description="Total missing cells")
    overall_missing_percentage: float = Field(
        ge=0.0, le=100.0,
        description="Overall missing percentage"
    )
    columns_with_missing: int = Field(
        ge=0,
        description="Number of columns with at least one missing value"
    )
    column_details: List[ColumnMissing] = Field(
        default_factory=list,
        description="Missing value details per column"
    )
    complete_row_count: int = Field(
        ge=0,
        description="Number of rows with no missing values"
    )


class DuplicateGroup(BaseModel):
    """A group of duplicate rows."""
    model_config = ConfigDict(frozen=True)
    
    indices: List[int] = Field(
        description="Row indices that are duplicates of each other"
    )
    count: int = Field(ge=2, description="Number of duplicates in this group")


class DuplicateReport(BaseModel):
    """Report on duplicate rows in the dataset."""
    model_config = ConfigDict(frozen=True)
    
    total_rows: int = Field(ge=0, description="Total number of rows")
    duplicate_row_count: int = Field(
        ge=0,
        description="Number of rows that are duplicates"
    )
    unique_row_count: int = Field(ge=0, description="Number of unique rows")
    duplicate_percentage: float = Field(
        ge=0.0, le=100.0,
        description="Percentage of duplicate rows"
    )
    duplicate_groups: List[DuplicateGroup] = Field(
        default_factory=list,
        description="Groups of duplicate rows (sample)"
    )
    columns_checked: List[str] = Field(
        default_factory=list,
        description="Columns used for duplicate detection"
    )


class TypeInconsistency(BaseModel):
    """Type inconsistency details for a single column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    detected_types: Dict[str, int] = Field(
        description="Mapping of Python type name to count"
    )
    dominant_type: str = Field(description="Most common type")
    inconsistent_percentage: float = Field(
        ge=0.0, le=100.0,
        description="Percentage of values not matching dominant type"
    )
    sample_inconsistent: List[Dict[str, Any]] = Field(
        default_factory=list,
        max_length=10,
        description="Sample of inconsistent values with their types"
    )


class TypeConsistencyReport(BaseModel):
    """Report on data type consistency within columns."""
    model_config = ConfigDict(frozen=True)
    
    total_columns: int = Field(ge=0, description="Total columns checked")
    consistent_columns: int = Field(ge=0, description="Columns with consistent types")
    inconsistent_columns: int = Field(ge=0, description="Columns with type mixing")
    inconsistencies: List[TypeInconsistency] = Field(
        default_factory=list,
        description="Details of type inconsistencies"
    )


class ColumnOutliers(BaseModel):
    """Outlier details for a single numeric column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    method: OutlierMethod = Field(description="Detection method used")
    outlier_count: int = Field(ge=0, description="Number of outliers detected")
    outlier_percentage: float = Field(
        ge=0.0, le=100.0,
        description="Percentage of values that are outliers"
    )
    lower_bound: Optional[float] = Field(
        default=None,
        description="Lower bound for non-outlier values"
    )
    upper_bound: Optional[float] = Field(
        default=None,
        description="Upper bound for non-outlier values"
    )
    outlier_values: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Sample outlier values with indices"
    )
    statistics: Dict[str, float] = Field(
        default_factory=dict,
        description="Relevant statistics (mean, median, std, etc.)"
    )


class OutlierReport(BaseModel):
    """Report on statistical outliers in numeric columns."""
    model_config = ConfigDict(frozen=True)
    
    numeric_column_count: int = Field(
        ge=0,
        description="Number of numeric columns analyzed"
    )
    columns_with_outliers: int = Field(
        ge=0,
        description="Number of columns with at least one outlier"
    )
    total_outliers: int = Field(ge=0, description="Total outliers detected")
    method_used: OutlierMethod = Field(description="Primary detection method")
    column_details: List[ColumnOutliers] = Field(
        default_factory=list,
        description="Outlier details per column"
    )


# =============================================================================
# Output Schemas - Summary and Metadata
# =============================================================================

class QualityIssue(BaseModel):
    """A single quality issue detected."""
    model_config = ConfigDict(frozen=True)
    
    category: str = Field(description="Issue category")
    severity: SeverityLevel = Field(description="Severity level")
    message: str = Field(description="Human-readable description")
    column: Optional[str] = Field(default=None, description="Affected column")
    affected_rows: int = Field(ge=0, description="Number of affected rows")


class AuditSummary(BaseModel):
    """High-level summary of audit findings."""
    model_config = ConfigDict(frozen=True)
    
    overall_quality_score: float = Field(
        ge=0.0, le=100.0,
        description="Overall data quality score (0-100)"
    )
    total_issues: int = Field(ge=0, description="Total issues detected")
    critical_issues: int = Field(ge=0, description="Critical severity issues")
    warning_issues: int = Field(ge=0, description="Warning severity issues")
    info_issues: int = Field(ge=0, description="Info severity issues")
    issues: List[QualityIssue] = Field(
        default_factory=list,
        description="List of detected issues"
    )
    checks_performed: List[str] = Field(
        default_factory=list,
        description="List of audit checks that were performed"
    )
    checks_skipped: List[str] = Field(
        default_factory=list,
        description="List of audit checks that were skipped"
    )


class AuditMetadata(BaseModel):
    """Metadata for reproducibility and tracing."""
    model_config = ConfigDict(frozen=True)
    
    # Identification
    audit_id: str = Field(description="Unique audit identifier")
    request_id: Optional[str] = Field(
        default=None,
        description="Original request ID if provided"
    )
    
    # Timing
    audit_start_utc: datetime = Field(description="Audit start time (UTC)")
    audit_end_utc: datetime = Field(description="Audit end time (UTC)")
    duration_seconds: float = Field(ge=0, description="Total audit duration")
    
    # Data source
    file_path: Optional[str] = Field(
        default=None,
        description="Source file path"
    )
    file_format: Optional[str] = Field(
        default=None,
        description="Detected file format"
    )
    data_hash: str = Field(
        description="SHA256 hash of input data for verification"
    )
    
    # Agent info
    agent_version: str = Field(description="Agent version")
    config_used: Dict[str, Any] = Field(
        default_factory=dict,
        description="Configuration used for this audit"
    )
    
    @staticmethod
    def compute_data_hash(data_bytes: bytes) -> str:
        """Compute SHA256 hash of data for reproducibility."""
        return hashlib.sha256(data_bytes).hexdigest()


# =============================================================================
# Complete Audit Result
# =============================================================================

class AuditResult(BaseModel):
    """Complete audit result containing all reports and metadata."""
    model_config = ConfigDict(frozen=True)
    
    # Metadata
    metadata: AuditMetadata = Field(description="Audit metadata")
    
    # Individual reports (None if check was skipped)
    schema_report: Optional[SchemaReport] = Field(
        default=None,
        description="Schema and structure report"
    )
    missing_report: Optional[MissingReport] = Field(
        default=None,
        description="Missing values report"
    )
    duplicate_report: Optional[DuplicateReport] = Field(
        default=None,
        description="Duplicate rows report"
    )
    type_consistency_report: Optional[TypeConsistencyReport] = Field(
        default=None,
        description="Type consistency report"
    )
    outlier_report: Optional[OutlierReport] = Field(
        default=None,
        description="Outlier detection report"
    )
    
    # Summary
    summary: AuditSummary = Field(description="High-level summary")
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize result to JSON string."""
        return self.model_dump_json(indent=indent)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return self.model_dump()
