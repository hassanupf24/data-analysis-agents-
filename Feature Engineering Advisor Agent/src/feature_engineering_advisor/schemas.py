from typing import List, Optional, Dict, Any, Union, Literal
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum

class ProblemType(str, Enum):
    REGRESSION = "regression"
    CLASSIFICATION = "classification"
    CLUSTERING = "clustering"
    UNKNOWN = "unknown"

class DataType(str, Enum):
    NUMERICAL = "numerical"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"
    TEXT = "text"
    BOOLEAN = "boolean"
    UNKNOWN = "unknown"

class FeatureAction(str, Enum):
    KEEP = "keep"
    DROP = "drop"
    TRANSFORM = "transform"

class TransformationType(str, Enum):
    ONE_HOT_ENCODING = "one_hot_encoding"
    ORDINAL_ENCODING = "ordinal_encoding"
    TARGET_ENCODING = "target_encoding"
    LOG_TRANSFORM = "log_transform"
    SCALING_STANDARD = "scaling_standard"
    SCALING_MINMAX = "scaling_minmax"
    BINNING = "binning"
    DATE_COMPONENT_EXTRACTION = "date_component_extraction"
    TEXT_VECTORIZATION = "text_vectorization"
    IMPUTATION = "imputation"
    NONE = "none"

class LeakageRiskLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"

class FeatureAnalysis(BaseModel):
    feature_name: str
    detected_type: DataType
    missing_count: int
    missing_percentage: float
    unique_count: int
    is_constant: bool = False
    is_id_candidate: bool = False
    correlation_with_target: Optional[float] = None  # None if not applicable/calculable
    skewness: Optional[float] = None

class LeakageAlert(BaseModel):
    feature_name: str
    risk_level: LeakageRiskLevel
    reason: str
    evidence: str # e.g., "Correlation 0.99 with target"

class FeatureRecommendation(BaseModel):
    feature_name: str
    action: FeatureAction
    recommended_transformation: TransformationType
    alternative_transformations: List[TransformationType] = []
    rationale: str
    parameters: Dict[str, Any] = {} # e.g., {"bins": 5} for binning

class FeatureEngineeringRequest(BaseModel):
    target_column: Optional[str] = None
    problem_type: ProblemType = ProblemType.UNKNOWN
    max_categories_for_one_hot: int = 10
    skew_threshold: float = 0.5
    correlation_threshold: float = 0.95 # usage for leakage or removing redundant features

    model_config = ConfigDict(arbitrary_types_allowed=True)

class FeatureEngineeringResponse(BaseModel):
    analysis_summary: Dict[str, Any] # General stats
    features_analysis: List[FeatureAnalysis]
    recommendations: List[FeatureRecommendation]
    leakage_alerts: List[LeakageAlert]
    excluded_features: List[str] # List of features suggested to be dropped
    
    pipeline_steps_suggestion: List[str] # High level text description of steps
