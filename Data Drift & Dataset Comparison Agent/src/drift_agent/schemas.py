from enum import Enum
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, ConfigDict
import numpy as np

class DataType(str, Enum):
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"
    UNKNOWN = "unknown"

class DriftMethod(str, Enum):
    KS_TEST = "kolmogorov_smirnov"
    CHI_SQUARE = "chi_square"
    PSI = "population_stability_index"
    KL_DIVERGENCE = "kullback_leibler_divergence"
    HEURISTIC = "heuristic" # e.g. rule based for categorical unique values

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ColumnSchema(BaseModel):
    name: str
    dtype: str
    count: int
    missing_count: int
    
    model_config = ConfigDict(frozen=True)

class SchemaComparison(BaseModel):
    reference_columns: List[str]
    current_columns: List[str]
    added_columns: List[str]
    removed_columns: List[str]
    type_mismatches: Dict[str, Dict[str, str]] # col -> {ref: type, cur: type}

class DriftMetric(BaseModel):
    method: DriftMethod
    score: float # test statistic or divergence value
    p_value: Optional[float] = None
    threshold: float
    is_drifted: bool

class DistributionInfo(BaseModel):
    # Summary stats for visualization/reporting
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    max: Optional[float] = None
    quantiles: Dict[str, float] = Field(default_factory=dict)
    top_categories: Dict[str, float] = Field(default_factory=dict) # value -> frequency

class ColumnComparison(BaseModel):
    column_name: str
    column_type: DataType
    reference_distribution: DistributionInfo
    current_distribution: DistributionInfo
    drift_metrics: List[DriftMetric]
    drift_detected: bool
    risk_contribution: RiskLevel
    
class DriftReport(BaseModel):
    report_id: str
    timestamp: str
    metadata: Dict[str, Any]
    
    schema_check: SchemaComparison
    column_drifts: List[ColumnComparison]
    
    overall_drift_detected: bool
    risk_assessment: RiskLevel
    summary_text: str
    
    # Assumptions and limitations
    assumptions: List[str]
    limitations: List[str]
