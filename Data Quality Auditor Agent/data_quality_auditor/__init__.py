"""
Data Quality Auditor Agent

A deterministic, auditable, and reproducible Python agent for comprehensive 
dataset quality auditing. Designed for professional data analysis workflows.

Responsibilities:
- Perform read-only inspection of tabular datasets
- Produce structured audit reports for downstream agents
- Maintain full reproducibility through logging and metadata

Constraints:
- No data cleaning or modification
- No domain inference
- No visualization
- No modeling
"""

from data_quality_auditor.agent import DataQualityAuditorAgent
from data_quality_auditor.schemas import (
    AuditRequest,
    AuditConfig,
    AuditResult,
    SchemaReport,
    MissingReport,
    DuplicateReport,
    TypeConsistencyReport,
    OutlierReport,
    AuditSummary,
    AuditMetadata,
)

__version__ = "1.0.0"
__author__ = "Data Quality Auditor Team"

__all__ = [
    # Main agent
    "DataQualityAuditorAgent",
    # Input schemas
    "AuditRequest",
    "AuditConfig",
    # Output schemas
    "AuditResult",
    "SchemaReport",
    "MissingReport",
    "DuplicateReport",
    "TypeConsistencyReport",
    "OutlierReport",
    "AuditSummary",
    "AuditMetadata",
    # Version
    "__version__",
]
