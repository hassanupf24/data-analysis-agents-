"""
Visualization Recommendation & Validation Agent

A deterministic agent that recommends correct visualizations 
and prevents misleading charts for professional data analysis.

Stage 1 - Open Source Implementation
"""

from visualization_advisor.agent import VisualizationAdvisorAgent
from visualization_advisor.schemas import (
    # Input schemas
    VisualizationRequest,
    VisualizationConfig,
    ValidationRequest,
    ColumnInfo,
    # Output schemas  
    VisualizationResult,
    ChartRecommendation,
    ValidationResult,
    ValidationChecklist,
    # Enums
    DataType,
    AnalyticalIntent,
    ChartType,
    ValidationSeverity,
)

__version__ = "1.0.0"
__author__ = "Antigravity AI Agent System"

__all__ = [
    # Main agent
    "VisualizationAdvisorAgent",
    # Input schemas
    "VisualizationRequest",
    "VisualizationConfig",
    "ValidationRequest",
    "ColumnInfo",
    # Output schemas
    "VisualizationResult",
    "ChartRecommendation",
    "ValidationResult",
    "ValidationChecklist",
    # Enums
    "DataType",
    "AnalyticalIntent",
    "ChartType",
    "ValidationSeverity",
]
