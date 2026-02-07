"""
Pydantic Schemas for Visualization Recommendation & Validation Agent

Defines strict input and output schemas for deterministic, 
reproducible visualization recommendations and validations.

All schemas are immutable (frozen) to prevent accidental modification.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from pydantic import BaseModel, Field, ConfigDict, field_validator
import hashlib


# =============================================================================
# Enums - Core Type Definitions
# =============================================================================

class DataType(str, Enum):
    """
    Semantic data types for visual encoding decisions.
    
    These are higher-level than pandas dtypes and determine
    valid visual encodings.
    """
    # Quantitative types
    CONTINUOUS = "continuous"       # Measured numeric values (e.g., revenue, temperature)
    DISCRETE = "discrete"           # Countable numeric values (e.g., count of items)
    
    # Categorical types
    NOMINAL = "nominal"             # Categories without order (e.g., country, color)
    ORDINAL = "ordinal"             # Ordered categories (e.g., low/medium/high)
    BINARY = "binary"               # Two-value categorical (e.g., yes/no, true/false)
    
    # Temporal types
    TEMPORAL = "temporal"           # Datetime values
    TEMPORAL_INTERVAL = "temporal_interval"  # Date ranges/periods
    
    # Special types
    GEOGRAPHIC = "geographic"       # Location data (lat/lon, region names)
    IDENTIFIER = "identifier"       # Unique IDs (should not be visualized as data)
    TEXT = "text"                   # Free-form text
    UNKNOWN = "unknown"             # Cannot be determined


class AnalyticalIntent(str, Enum):
    """
    The analytical purpose driving visualization choice.
    
    Maps to Shneiderman's Visual Information Seeking Mantra
    and common analytical tasks.
    """
    # Comparison intents
    COMPARE_VALUES = "compare_values"           # Compare magnitudes across categories
    COMPARE_DISTRIBUTIONS = "compare_distributions"  # Compare data spread
    COMPARE_PROPORTIONS = "compare_proportions"     # Compare parts of whole
    
    # Trend and pattern intents
    SHOW_TREND = "show_trend"                   # Show change over time
    SHOW_CHANGE = "show_change"                 # Show before/after or delta
    
    # Relationship intents
    SHOW_CORRELATION = "show_correlation"       # Show relationship between variables
    SHOW_HIERARCHY = "show_hierarchy"           # Show parent-child relationships
    SHOW_FLOW = "show_flow"                     # Show movement between states
    
    # Distribution intents
    SHOW_DISTRIBUTION = "show_distribution"     # Show data spread/shape
    SHOW_COMPOSITION = "show_composition"       # Show parts of a whole
    SHOW_RANKING = "show_ranking"               # Show ordered values
    
    # Geospatial intents
    SHOW_GEOGRAPHIC = "show_geographic"         # Show location-based data


class ChartType(str, Enum):
    """
    Supported chart types with their visual encoding properties.
    
    This is a curated list of charts with clear statistical validity.
    Excludes charts prone to misinterpretation.
    """
    # Bar charts
    BAR_VERTICAL = "bar_vertical"
    BAR_HORIZONTAL = "bar_horizontal"
    BAR_GROUPED = "bar_grouped"
    BAR_STACKED = "bar_stacked"
    BAR_100_PERCENT = "bar_100_percent"
    
    # Line charts
    LINE = "line"
    LINE_MULTI = "line_multi"
    AREA = "area"
    AREA_STACKED = "area_stacked"
    
    # Scatter and relationship
    SCATTER = "scatter"
    SCATTER_MATRIX = "scatter_matrix"
    BUBBLE = "bubble"
    
    # Distribution charts
    HISTOGRAM = "histogram"
    BOX_PLOT = "box_plot"
    VIOLIN = "violin"
    DENSITY = "density"
    STRIP = "strip"
    
    # Part-to-whole
    PIE = "pie"  # With strong caveats
    DONUT = "donut"  # With strong caveats
    TREEMAP = "treemap"
    SUNBURST = "sunburst"
    WAFFLE = "waffle"
    
    # Specialized
    HEATMAP = "heatmap"
    PARALLEL_COORDINATES = "parallel_coordinates"
    RADAR = "radar"  # With caveats
    SLOPE = "slope"
    LOLLIPOP = "lollipop"
    DOT_PLOT = "dot_plot"
    
    # Geographic
    CHOROPLETH = "choropleth"
    POINT_MAP = "point_map"
    
    # Tables (when charts are inappropriate)
    TABLE = "table"


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues."""
    ERROR = "error"           # Chart is fundamentally misleading
    WARNING = "warning"       # Chart may mislead or has usability issues  
    INFO = "info"             # Suggestion for improvement
    PASS = "pass"             # Validation check passed


class EncodingChannel(str, Enum):
    """
    Visual encoding channels available for data mapping.
    
    Based on Cleveland & McGill's ranking of perceptual accuracy.
    """
    POSITION_X = "position_x"       # Most accurate
    POSITION_Y = "position_y"       # Most accurate
    LENGTH = "length"               # High accuracy
    ANGLE = "angle"                 # Lower accuracy
    AREA = "area"                   # Lower accuracy
    COLOR_HUE = "color_hue"         # Categorical only
    COLOR_SATURATION = "color_saturation"  # Ordinal/quantitative
    COLOR_LUMINANCE = "color_luminance"    # Ordinal/quantitative
    SHAPE = "shape"                 # Categorical, limited values
    SIZE = "size"                   # Low accuracy for quantities
    TEXTURE = "texture"             # Categorical, accessibility issues


# =============================================================================
# Input Schemas
# =============================================================================

class ColumnInfo(BaseModel):
    """Information about a single column for visualization decisions."""
    model_config = ConfigDict(frozen=True)
    
    name: str = Field(description="Column name")
    data_type: DataType = Field(description="Semantic data type")
    unique_count: int = Field(ge=0, description="Number of unique values")
    null_count: int = Field(ge=0, default=0, description="Number of null values")
    total_count: int = Field(ge=1, description="Total number of rows")
    sample_values: List[Any] = Field(
        default_factory=list,
        max_length=10,
        description="Sample values for context"
    )
    
    # Type-specific metadata
    min_value: Optional[float] = Field(default=None, description="Minimum value (numeric)")
    max_value: Optional[float] = Field(default=None, description="Maximum value (numeric)")
    is_sorted: Optional[bool] = Field(default=None, description="Whether values are sorted")
    has_negative: Optional[bool] = Field(default=None, description="Whether negative values exist")
    categories: Optional[List[str]] = Field(
        default=None,
        max_length=50,
        description="Category values (if categorical)"
    )
    
    @property
    def cardinality(self) -> float:
        """Ratio of unique values to total values."""
        if self.total_count == 0:
            return 0.0
        return self.unique_count / self.total_count
    
    @property
    def is_high_cardinality(self) -> bool:
        """Check if column has high cardinality (>20 unique values or >50% unique)."""
        return self.unique_count > 20 or self.cardinality > 0.5


class VisualizationContext(BaseModel):
    """Context about the overall dataset and constraints."""
    model_config = ConfigDict(frozen=True)
    
    row_count: int = Field(ge=0, description="Total rows in dataset")
    column_count: int = Field(ge=0, description="Total columns in dataset")
    
    # Rendering constraints
    target_width_px: Optional[int] = Field(
        default=None,
        ge=200, le=4000,
        description="Target rendering width in pixels"
    )
    target_height_px: Optional[int] = Field(
        default=None,
        ge=200, le=4000,
        description="Target rendering height in pixels"
    )
    
    # Accessibility requirements
    require_colorblind_safe: bool = Field(
        default=False,
        description="Whether colorblind-safe palettes are required"
    )
    require_screen_reader_friendly: bool = Field(
        default=False,
        description="Whether screen reader compatibility is required"
    )


class VisualizationConfig(BaseModel):
    """Configuration for visualization recommendation."""
    model_config = ConfigDict(frozen=True)
    
    # Recommendation limits
    max_recommendations: int = Field(
        default=5,
        ge=1, le=10,
        description="Maximum number of chart recommendations to return"
    )
    
    # Validation strictness
    strict_validation: bool = Field(
        default=True,
        description="If True, reject charts with any ERROR-level issues"
    )
    
    # Include explanations
    include_rationale: bool = Field(
        default=True,
        description="Include detailed rationale for each recommendation"
    )
    
    include_anti_patterns: bool = Field(
        default=True,
        description="Include list of charts to avoid and why"
    )
    
    # Chart preferences (for ranking)
    prefer_simplicity: bool = Field(
        default=True,
        description="Prefer simpler charts over complex ones"
    )
    allow_pie_charts: bool = Field(
        default=False,
        description="Allow pie/donut charts (disabled by default due to accuracy issues)"
    )
    allow_3d: bool = Field(
        default=False,
        description="Allow 3D charts (disabled due to perception issues)"
    )


class VisualizationRequest(BaseModel):
    """Input schema for visualization recommendation requests."""
    model_config = ConfigDict(frozen=True)
    
    # Data columns to visualize (1-4 columns typical)
    columns: List[ColumnInfo] = Field(
        min_length=1,
        max_length=10,
        description="Columns to include in visualization"
    )
    
    # Analytical intent
    intent: AnalyticalIntent = Field(
        description="The analytical purpose of the visualization"
    )
    
    # Optional context
    context: Optional[VisualizationContext] = Field(
        default=None,
        description="Dataset context and constraints"
    )
    
    # Configuration
    config: VisualizationConfig = Field(
        default_factory=VisualizationConfig,
        description="Recommendation configuration"
    )
    
    # Request metadata
    request_id: Optional[str] = Field(
        default=None,
        description="Optional unique identifier for this request"
    )
    
    @field_validator("columns")
    @classmethod
    def validate_columns(cls, v):
        """Ensure columns have consistent row counts."""
        if len(v) > 1:
            row_counts = [col.total_count for col in v]
            if len(set(row_counts)) > 1:
                raise ValueError("All columns must have the same total_count")
        return v


class ProposedVisualization(BaseModel):
    """A proposed visualization to validate."""
    model_config = ConfigDict(frozen=True)
    
    chart_type: ChartType = Field(description="The proposed chart type")
    
    # Data mappings
    x_column: Optional[str] = Field(default=None, description="Column mapped to X axis")
    y_column: Optional[str] = Field(default=None, description="Column mapped to Y axis")
    color_column: Optional[str] = Field(default=None, description="Column mapped to color")
    size_column: Optional[str] = Field(default=None, description="Column mapped to size")
    facet_column: Optional[str] = Field(default=None, description="Column for faceting/small multiples")
    
    # Chart configuration (for validation)
    starts_at_zero: Optional[bool] = Field(
        default=None,
        description="Whether Y-axis starts at zero"
    )
    uses_dual_axis: bool = Field(
        default=False,
        description="Whether dual Y-axes are used"
    )
    uses_truncated_axis: bool = Field(
        default=False,
        description="Whether axis is truncated"
    )
    uses_logarithmic_scale: bool = Field(
        default=False,
        description="Whether logarithmic scale is used"
    )
    aspect_ratio: Optional[float] = Field(
        default=None, ge=0.1, le=10.0,
        description="Width/height ratio"
    )


class ValidationRequest(BaseModel):
    """Input schema for visualization validation requests."""
    model_config = ConfigDict(frozen=True)
    
    # The proposed visualization
    proposed: ProposedVisualization = Field(
        description="The proposed visualization to validate"
    )
    
    # Data columns involved
    columns: List[ColumnInfo] = Field(
        min_length=1,
        max_length=10,
        description="Columns used in the visualization"
    )
    
    # Stated intent
    intent: AnalyticalIntent = Field(
        description="The stated analytical purpose"
    )
    
    # Context
    context: Optional[VisualizationContext] = Field(
        default=None,
        description="Dataset context and constraints"
    )
    
    # Request metadata
    request_id: Optional[str] = Field(
        default=None,
        description="Optional unique identifier for this request"
    )


# =============================================================================
# Output Schemas - Recommendations
# =============================================================================

class EncodingRecommendation(BaseModel):
    """Recommended encoding for a specific column."""
    model_config = ConfigDict(frozen=True)
    
    column: str = Field(description="Column name")
    channel: EncodingChannel = Field(description="Recommended encoding channel")
    justification: str = Field(description="Why this encoding is recommended")


class AntiPattern(BaseModel):
    """A chart type to avoid and why."""
    model_config = ConfigDict(frozen=True)
    
    chart_type: ChartType = Field(description="Chart type to avoid")
    reason: str = Field(description="Why this chart should be avoided")
    severity: ValidationSeverity = Field(description="How problematic this would be")


class ChartRecommendation(BaseModel):
    """A single chart recommendation with full details."""
    model_config = ConfigDict(frozen=True)
    
    # Primary recommendation
    rank: int = Field(ge=1, description="Recommendation rank (1 = best)")
    chart_type: ChartType = Field(description="Recommended chart type")
    confidence: float = Field(
        ge=0.0, le=1.0,
        description="Confidence score (0-1)"
    )
    
    # Encodings
    encodings: List[EncodingRecommendation] = Field(
        default_factory=list,
        description="Recommended data-to-visual mappings"
    )
    
    # Rationale
    rationale: str = Field(description="Why this chart is recommended")
    strengths: List[str] = Field(default_factory=list, description="Advantages of this choice")
    limitations: List[str] = Field(default_factory=list, description="Known limitations")
    
    # Implementation guidance
    guidance: List[str] = Field(
        default_factory=list,
        description="Tips for correct implementation"
    )


class VisualizationResult(BaseModel):
    """Complete result of visualization recommendation."""
    model_config = ConfigDict(frozen=True)
    
    # Request info
    request_id: Optional[str] = Field(default=None, description="Original request ID")
    
    # Recommendations
    recommendations: List[ChartRecommendation] = Field(
        default_factory=list,
        description="Ranked chart recommendations"
    )
    
    # Anti-patterns
    anti_patterns: List[AntiPattern] = Field(
        default_factory=list,
        description="Charts to avoid"
    )
    
    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Processing metadata"
    )
    
    def get_best_recommendation(self) -> Optional[ChartRecommendation]:
        """Return the top recommendation, if any."""
        if self.recommendations:
            return self.recommendations[0]
        return None
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize result to JSON string."""
        return self.model_dump_json(indent=indent)


# =============================================================================
# Output Schemas - Validation
# =============================================================================

class ValidationIssue(BaseModel):
    """A single validation issue detected."""
    model_config = ConfigDict(frozen=True)
    
    code: str = Field(description="Issue code for programmatic handling")
    severity: ValidationSeverity = Field(description="Issue severity")
    message: str = Field(description="Human-readable description")
    affected_element: Optional[str] = Field(
        default=None,
        description="Which part of the chart is affected"
    )
    recommendation: str = Field(description="How to fix or mitigate")


class ChecklistItem(BaseModel):
    """A single item in the visualization checklist."""
    model_config = ConfigDict(frozen=True)
    
    category: str = Field(description="Checklist category")
    item: str = Field(description="What to check")
    status: ValidationSeverity = Field(description="Pass/Fail/Warning")
    details: Optional[str] = Field(default=None, description="Additional details")


class ValidationChecklist(BaseModel):
    """Complete checklist for final chart review."""
    model_config = ConfigDict(frozen=True)
    
    # Accuracy checks
    data_integrity: List[ChecklistItem] = Field(
        default_factory=list,
        description="Data representation accuracy checks"
    )
    
    # Scale and axis checks
    axis_integrity: List[ChecklistItem] = Field(
        default_factory=list,
        description="Axis and scale appropriateness"
    )
    
    # Encoding checks
    encoding_validity: List[ChecklistItem] = Field(
        default_factory=list,
        description="Visual encoding appropriateness"
    )
    
    # Accessibility checks
    accessibility: List[ChecklistItem] = Field(
        default_factory=list,
        description="Accessibility compliance"
    )
    
    # Interpretability checks  
    interpretability: List[ChecklistItem] = Field(
        default_factory=list,
        description="Clear interpretation possible"
    )
    
    @property
    def all_items(self) -> List[ChecklistItem]:
        """Return all checklist items as a flat list."""
        return (
            self.data_integrity +
            self.axis_integrity +
            self.encoding_validity +
            self.accessibility +
            self.interpretability
        )
    
    @property
    def pass_count(self) -> int:
        """Count of passed checks."""
        return sum(1 for item in self.all_items if item.status == ValidationSeverity.PASS)
    
    @property
    def total_count(self) -> int:
        """Total number of checks."""
        return len(self.all_items)


class ValidationResult(BaseModel):
    """Complete result of visualization validation."""
    model_config = ConfigDict(frozen=True)
    
    # Request info
    request_id: Optional[str] = Field(default=None, description="Original request ID")
    
    # Overall verdict
    is_valid: bool = Field(description="Whether visualization passes validation")
    overall_severity: ValidationSeverity = Field(
        description="Highest severity issue found"
    )
    
    # Issues
    issues: List[ValidationIssue] = Field(
        default_factory=list,
        description="All validation issues found"
    )
    
    # Checklist
    checklist: ValidationChecklist = Field(
        description="Complete validation checklist"
    )
    
    # Metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Processing metadata"
    )
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize result to JSON string."""
        return self.model_dump_json(indent=indent)


# =============================================================================
# Mapping Tables (Exported for Reference)
# =============================================================================

# This defines valid visual encodings for each data type
# Based on Munzner's visualization analysis framework
DATA_TYPE_ENCODINGS: Dict[DataType, List[EncodingChannel]] = {
    DataType.CONTINUOUS: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
        EncodingChannel.LENGTH,
        EncodingChannel.COLOR_SATURATION,
        EncodingChannel.COLOR_LUMINANCE,
        EncodingChannel.SIZE,
    ],
    DataType.DISCRETE: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
        EncodingChannel.LENGTH,
        EncodingChannel.SIZE,
    ],
    DataType.NOMINAL: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
        EncodingChannel.COLOR_HUE,
        EncodingChannel.SHAPE,
    ],
    DataType.ORDINAL: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
        EncodingChannel.COLOR_SATURATION,
        EncodingChannel.COLOR_LUMINANCE,
        EncodingChannel.SIZE,
    ],
    DataType.BINARY: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
        EncodingChannel.COLOR_HUE,
        EncodingChannel.SHAPE,
    ],
    DataType.TEMPORAL: [
        EncodingChannel.POSITION_X,
    ],
    DataType.GEOGRAPHIC: [
        EncodingChannel.POSITION_X,
        EncodingChannel.POSITION_Y,
    ],
}


# Intent to chart type mapping with priorities
# Higher values = stronger recommendation
INTENT_CHART_MAPPING: Dict[AnalyticalIntent, Dict[ChartType, int]] = {
    AnalyticalIntent.COMPARE_VALUES: {
        ChartType.BAR_HORIZONTAL: 10,
        ChartType.BAR_VERTICAL: 9,
        ChartType.LOLLIPOP: 8,
        ChartType.DOT_PLOT: 7,
    },
    AnalyticalIntent.COMPARE_DISTRIBUTIONS: {
        ChartType.BOX_PLOT: 10,
        ChartType.VIOLIN: 9,
        ChartType.HISTOGRAM: 8,
        ChartType.DENSITY: 7,
        ChartType.STRIP: 6,
    },
    AnalyticalIntent.COMPARE_PROPORTIONS: {
        ChartType.BAR_100_PERCENT: 10,
        ChartType.WAFFLE: 8,
        ChartType.TREEMAP: 6,
        ChartType.PIE: 4,  # Low due to accuracy issues
    },
    AnalyticalIntent.SHOW_TREND: {
        ChartType.LINE: 10,
        ChartType.AREA: 7,
        ChartType.BAR_VERTICAL: 5,
    },
    AnalyticalIntent.SHOW_CHANGE: {
        ChartType.SLOPE: 10,
        ChartType.BAR_GROUPED: 8,
        ChartType.LINE: 7,
    },
    AnalyticalIntent.SHOW_CORRELATION: {
        ChartType.SCATTER: 10,
        ChartType.HEATMAP: 7,
        ChartType.SCATTER_MATRIX: 6,
    },
    AnalyticalIntent.SHOW_DISTRIBUTION: {
        ChartType.HISTOGRAM: 10,
        ChartType.BOX_PLOT: 9,
        ChartType.VIOLIN: 8,
        ChartType.DENSITY: 7,
    },
    AnalyticalIntent.SHOW_COMPOSITION: {
        ChartType.BAR_STACKED: 10,
        ChartType.AREA_STACKED: 8,
        ChartType.TREEMAP: 7,
        ChartType.WAFFLE: 6,
        ChartType.PIE: 4,
    },
    AnalyticalIntent.SHOW_RANKING: {
        ChartType.BAR_HORIZONTAL: 10,
        ChartType.LOLLIPOP: 9,
        ChartType.DOT_PLOT: 8,
    },
    AnalyticalIntent.SHOW_HIERARCHY: {
        ChartType.TREEMAP: 10,
        ChartType.SUNBURST: 8,
    },
    AnalyticalIntent.SHOW_FLOW: {
        ChartType.PARALLEL_COORDINATES: 8,
    },
    AnalyticalIntent.SHOW_GEOGRAPHIC: {
        ChartType.CHOROPLETH: 10,
        ChartType.POINT_MAP: 9,
    },
}
