from typing import List, Optional, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, Field, validator

class AnalysisType(str, Enum):
    T_TEST_IND = "t_test_ind"
    ANOVA_ONE_WAY = "anova_one_way"
    LINEAR_REGRESSION = "linear_regression"

class ColumnRole(str, Enum):
    TARGET = "target"          # Dependent variable (y)
    FEATURE = "feature"        # Independent variable (x)
    GROUP = "group"            # Categorical grouping variable

class VariableMap(BaseModel):
    """Mapping of roles to column names."""
    target: str
    features: Optional[List[str]] = None
    group: Optional[str] = None

class AnalysisConfig(BaseModel):
    alpha: float = Field(0.05, ge=0.0, le=1.0, description="Significance level for hypothesis tests")

class AssumptionCheckInput(BaseModel):
    """Input payload for the agent."""
    analysis_type: AnalysisType
    data: List[Dict[str, Any]] = Field(..., description="The dataset as a list of records (JSON style)")
    variables: VariableMap
    config: AnalysisConfig = Field(default_factory=AnalysisConfig)

    @validator('data')
    def check_data_not_empty(cls, v):
        if not v:
            raise ValueError("Data cannot be empty")
        return v

class DiagnosticResult(BaseModel):
    """Result of a single statistical diagnostic test."""
    assumption_name: str
    test_name: str
    statistic: float
    p_value: Optional[float]
    passed: bool
    details: str
    severity: str = "critical" # critical, warning

class AssumptionReport(BaseModel):
    """Final output report."""
    analysis_type: AnalysisType
    total_samples: int
    overall_status: str # PASS, FAIL, CAUTION
    diagnostics: List[DiagnosticResult]
    implications: List[str]
    limitations: List[str]
