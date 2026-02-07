"""
EDA Narrator Agent

A modular, deterministic agent for performing structured exploratory data analysis.
Produces evidence-based analytical reports with strict separation of facts and interpretations.

Single Responsibility: Perform structured EDA and produce machine-readable artifacts
with concise analytical summaries grounded in statistical evidence.

Key Features:
    - Deterministic and reproducible analysis
    - Strict input/output schemas (Pydantic)
    - Separated observed facts from interpretations
    - Full audit logging
    - No causal claims or speculative language
"""

from eda_narrator.agent import EDANarratorAgent
from eda_narrator.schemas import (
    # Input schemas
    EDARequest,
    EDAConfig,
    # Output schemas
    EDAResult,
    DescriptiveStatsReport,
    DistributionReport,
    CorrelationReport,
    AnalyticalSummary,
    EDAMetadata,
    # Enums
    CorrelationMethod,
    NormalityTest,
)

__version__ = "1.0.0"
__author__ = "AI Agent System"

__all__ = [
    # Agent
    "EDANarratorAgent",
    # Input schemas  
    "EDARequest",
    "EDAConfig",
    # Output schemas
    "EDAResult",
    "DescriptiveStatsReport",
    "DistributionReport",
    "CorrelationReport",
    "AnalyticalSummary",
    "EDAMetadata",
    # Enums
    "CorrelationMethod",
    "NormalityTest",
    # Version
    "__version__",
]
