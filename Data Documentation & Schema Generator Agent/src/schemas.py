from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ColumnProfile(BaseModel):
    name: str = Field(..., description="Name of the column")
    primary_type: str = Field(..., description="Inferred primary data type (Numerical, Categorical, Datetime, Text, ID, etc.)")
    python_dtype: str = Field(..., description="Actual Python/Numpy dtype string")
    
    # Completeness
    total_count: int
    null_count: int
    null_ratio: float
    
    # Uniqueness
    unique_count: int
    unique_ratio: float
    is_unique: bool
    
    # Statistical properties (nullable as they depend on type)
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    mean_value: Optional[float] = None
    median_value: Optional[float] = None
    mode_value: Optional[Any] = None
    
    # For categoricals
    top_frequent_values: Optional[Dict[str, int]] = Field(None, description="Examples of most frequent values and their counts")
    
    # Quality flags
    warnings: List[str] = Field(default_factory=list, description="List of potential issues or ambiguities")
    
    # Explicit uncertainty notes
    uncertainty_notes: List[str] = Field(default_factory=list, description="Notes where the agent is unsure about the property")

class DatasetDocumentation(BaseModel):
    dataset_name: str = "Unknown Dataset"
    generated_at: str
    row_count: int
    column_count: int
    memory_usage_kb: float
    
    columns: Dict[str, ColumnProfile]
    
    primary_key_candidates: List[str] = Field(default_factory=list, description="Columns that uniquely identify a row")
    ambiguous_columns: List[str] = Field(default_factory=list, description="Columns that require manual review due to unclear structure")
    
    overview_summary: str = Field(..., description="A high-level natural language summary of the dataset structure")
