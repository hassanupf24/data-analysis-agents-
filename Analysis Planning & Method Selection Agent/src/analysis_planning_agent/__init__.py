"""
Analysis Planning and Method Selection Agent.

A modular AI agent for recommending appropriate analytical methods
before execution. Part of the open-source data analysis agent system.

This agent:
- Classifies analytical objectives (descriptive, comparative, predictive, etc.)
- Assesses dataset suitability (size, types, quality)
- Recommends valid methods with justification
- Explicitly rules out invalid methods
- Identifies data gaps and prerequisites

IMPORTANT: This agent does NOT execute any analysis.
It only provides planning and recommendations.

Example:
    ```python
    from analysis_planning_agent import AnalysisPlanningAgent
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_description": "Compare customer satisfaction between regions",
        "data": [{"region": "A", "satisfaction": 4.2}, ...],
        "target_column": "satisfaction",
        "group_columns": ["region"]
    })
    
    # Access recommendations
    for method in result["recommended_methods"]:
        print(f"{method['rank']}. {method['method_name']} (score: {method['suitability_score']})")
        print(f"   Justification: {method['justification']}")
    ```
"""

__version__ = "1.0.0"
__author__ = "Data Analysis Agent System"

from .agent import AnalysisPlanningAgent, analyze_and_plan
from .schemas import (
    # Input schemas
    AnalysisPlanningInput,
    UserConstraints,
    
    # Output schemas
    AnalysisPlanningReport,
    ObjectiveClassification,
    DatasetAssessment,
    ColumnProfile,
    MethodRecommendation,
    MethodExclusion,
    PreconditionItem,
    DataGap,
    ReportMetadata,
    Prerequisite,
    
    # Enums
    ObjectiveCategory,
    VariableType,
    ConfidenceLevel,
    SeverityLevel,
    PreconditionStatus
)
from .knowledge_base import (
    MethodDefinition,
    METHOD_REGISTRY,
    get_method,
    get_methods_by_category,
    get_all_methods
)

__all__ = [
    # Main class
    "AnalysisPlanningAgent",
    "analyze_and_plan",
    
    # Input schemas
    "AnalysisPlanningInput",
    "UserConstraints",
    
    # Output schemas
    "AnalysisPlanningReport",
    "ObjectiveClassification",
    "DatasetAssessment",
    "ColumnProfile",
    "MethodRecommendation",
    "MethodExclusion",
    "PreconditionItem",
    "DataGap",
    "ReportMetadata",
    "Prerequisite",
    
    # Enums
    "ObjectiveCategory",
    "VariableType",
    "ConfidenceLevel",
    "SeverityLevel",
    "PreconditionStatus",
    
    # Knowledge base
    "MethodDefinition",
    "METHOD_REGISTRY",
    "get_method",
    "get_methods_by_category",
    "get_all_methods",
]
