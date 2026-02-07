# Analysis Planning and Method Selection Agent

A modular AI agent that recommends appropriate analytical methods before execution. Part of the open-source Python-based data analysis agent system.

## Overview

This agent acts as an expert advisor that:

1. **Classifies analytical objectives** - Maps user intent to formal categories (descriptive, comparative, predictive, etc.)
2. **Assesses dataset suitability** - Evaluates size, variable types, and quality indicators
3. **Recommends valid methods** - Provides ranked recommendations with justifications and trade-offs
4. **Explicitly excludes invalid methods** - Explains why certain methods are inappropriate
5. **Identifies data gaps** - Highlights prerequisites and missing requirements

**IMPORTANT**: This agent does NOT execute any analysis. It only provides planning and recommendations.

## Installation

```bash
# Clone or copy the agent to your project
cd "Analysis Planning & Method Selection Agent"

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

```python
from src.analysis_planning_agent import AnalysisPlanningAgent

# Create agent
agent = AnalysisPlanningAgent()

# Prepare your data
data = [
    {"group": "Treatment", "score": 85, "age": 32},
    {"group": "Treatment", "score": 78, "age": 28},
    {"group": "Control", "score": 72, "age": 30},
    {"group": "Control", "score": 68, "age": 35},
    # ... more records
]

# Run analysis planning
result = agent.run({
    "objective_description": "Compare treatment effectiveness between groups",
    "data": data,
    "target_column": "score",
    "group_columns": ["group"]
})

# Access recommendations
for method in result["recommended_methods"]:
    print(f"{method['rank']}. {method['method_name']}")
    print(f"   Score: {method['suitability_score']}/100")
    print(f"   Justification: {method['justification']}")
```

## Input Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `objective_description` | str | One of these | Free-text description of your goal |
| `objective_type` | enum | required | Explicit category (descriptive, comparative, etc.) |
| `data` | List[Dict] | ✓ | Dataset as list of records |
| `target_column` | str | | Target/outcome variable name |
| `group_columns` | List[str] | | Grouping variable(s) for comparisons |
| `feature_columns` | List[str] | | Predictor variables for modeling |
| `datetime_column` | str | | Datetime column for time series |
| `constraints` | Dict | | User constraints (see below) |

### Constraints

```python
{
    "require_interpretability": True,  # Prefer interpretable models
    "require_parametric": False,       # Force non-parametric methods
    "max_complexity": "medium",        # low/medium/high
    "excluded_methods": ["random_forest_classification"],
    "preferred_methods": ["logistic_regression_binary"]
}
```

## Output Schema

The agent returns a comprehensive report:

```python
{
    "classified_objective": {
        "primary_category": "comparative",
        "subtype": "two_group_independent",
        "confidence": "high",
        "inferred_from": "...",
        "alternative_interpretations": [...],
        "clarification_needed": False
    },
    "dataset_assessment": {
        "n_rows": 100,
        "n_columns": 5,
        "size_category": "moderate",
        "complete_case_pct": 95.0,
        "column_profiles": [...],
        "quality_flags": [...]
    },
    "recommended_methods": [
        {
            "rank": 1,
            "method_id": "welch_t_test",
            "method_name": "Welch's T-Test",
            "suitability_score": 85,
            "justification": "...",
            "assumptions": [...],
            "trade_offs": [...]
        }
    ],
    "excluded_methods": [
        {
            "method_id": "anova_one_way",
            "method_name": "One-Way ANOVA",
            "reason": "Requires 3+ groups, found 2",
            "recommended_alternative": "t_test_independent"
        }
    ],
    "preconditions_checklist": [...],
    "data_gaps": [...],
    "summary": "...",
    "metadata": {...}
}
```

## Supported Analytical Objectives

| Category | Description | Example |
|----------|-------------|---------|
| `descriptive` | Summarize/characterize data | "What is the average customer age?" |
| `comparative` | Compare groups/conditions | "Is treatment A better than B?" |
| `associational` | Examine relationships | "Is income related to spending?" |
| `predictive` | Build predictive models | "Predict customer churn" |
| `causal` | Infer causation | "Does the intervention cause improvement?" |
| `exploratory` | Discover patterns | "Find customer segments" |
| `time_series` | Analyze temporal patterns | "Forecast next month's sales" |

## Supported Methods (Phase 1)

### Comparative
- Independent T-Test, Welch's T-Test, Paired T-Test
- Mann-Whitney U, Wilcoxon Signed-Rank
- One-Way ANOVA, Kruskal-Wallis
- Chi-Square, Fisher's Exact

### Associational
- Pearson Correlation
- Spearman Rank Correlation

### Predictive
- Simple/Multiple Linear Regression
- Binary Logistic Regression
- Decision Trees (Classification/Regression)
- Random Forest (Classification/Regression)

### Exploratory
- PCA
- K-Means Clustering
- Hierarchical Clustering

## Architecture

```
analysis_planning_agent/
├── __init__.py              # Package exports
├── agent.py                 # Main Agent class
├── schemas.py               # Pydantic I/O models
├── objective_classifier.py  # Objective classification logic
├── dataset_assessor.py      # Dataset evaluation
├── method_recommender.py    # Recommendation engine
├── knowledge_base.py        # Method registry and rules
└── utils.py                 # Logging and helpers
```

## Design Principles

1. **Recommend, never execute** - The agent provides guidance only
2. **Multiple valid paths** - Always presents alternatives when they exist
3. **Explicit reasoning** - Every recommendation and exclusion is justified
4. **Conservative assessment** - Flags prerequisites rather than assuming
5. **Deterministic** - Same input always produces same output
6. **Auditable** - Complete trace of decision logic

## Limitations

1. Objective classification from free text is heuristic and may require confirmation
2. Sample size thresholds are guidelines, not absolute rules
3. Some complex designs (mixed-effects models, SEM) are not covered in Phase 1
4. Cannot assess data quality issues in depth (use Data Quality Auditor Agent)
5. Causal inference recommendations are conservative

## Integration with Other Agents

This agent works best as part of a pipeline:

1. **Data Quality Auditor** → Check data before planning
2. **Analysis Planning Agent** → Get method recommendations
3. **Statistical Assumption Checker** → Verify assumptions for chosen method
4. **Feature Engineering Advisor** → Prepare features for modeling

## Running Tests

```bash
cd "Analysis Planning & Method Selection Agent"
pytest tests/ -v
```

## License

Open source - part of the modular data analysis agent system.
