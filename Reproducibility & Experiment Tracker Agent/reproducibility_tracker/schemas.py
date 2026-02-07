from typing import List, Dict, Optional, Any, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class SystemInfo(BaseModel):
    python_version: str
    os_info: str
    cpu_info: Optional[str] = None
    memory_total_gb: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class GitInfo(BaseModel):
    branch: Optional[str] = None
    commit_hash: Optional[str] = None
    is_dirty: bool = False
    remote_url: Optional[str] = None
    
    model_config = ConfigDict(extra='ignore')

class DependencyInfo(BaseModel):
    packages: Dict[str, str]  # name -> version

class DatasetMetadata(BaseModel):
    name: str
    filepath: str
    size_bytes: int
    checksum_sha256: str
    last_modified: datetime
    description: Optional[str] = None

class ExperimentConfig(BaseModel):
    """Encapsulates configuration parameters for an experiment."""
    params: Dict[str, Any]
    random_seed: Optional[int] = None
    config_file_path: Optional[str] = None

class ExecutionStep(BaseModel):
    step_name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    status: str = "COMPLETED"
    details: Optional[Dict[str, Any]] = None

class ReproducibilityIssue(BaseModel):
    issue_type: str
    description: str
    risk_level: RiskLevel
    recommendation: str

class ReproducibilityReport(BaseModel):
    """Master document containing all reproducibility info."""
    experiment_id: str
    agent_version: str = "1.0.0"
    system_info: SystemInfo
    git_info: Optional[GitInfo] = None
    dependencies: DependencyInfo
    
    datasets: List[DatasetMetadata] = Field(default_factory=list)
    configuration: Optional[ExperimentConfig] = None
    execution_log: List[ExecutionStep] = Field(default_factory=list)
    
    issues: List[ReproducibilityIssue] = Field(default_factory=list)
    completeness_score: float = 0.0  # 0 to 1
    
    def add_issue(self, type: str, desc: str, risk: RiskLevel, rec: str):
        self.issues.append(ReproducibilityIssue(
            issue_type=type, description=desc, risk_level=risk, recommendation=rec
        ))
