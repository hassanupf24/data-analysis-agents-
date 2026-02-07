# Visualization Recommendation & Validation Agent

A deterministic, auditable Python agent for recommending correct visualizations and preventing misleading charts in professional data analysis.

## Overview

The **Visualization Recommendation & Validation Agent** maps data types to valid visual encodings, recommends charts based on analytical intent, identifies misleading visualization choices, and provides validation checklists for final charts. It adheres to strict single-responsibility principles and produces structured reports.

## Features

- **Data Type Mapping**: Maps semantic data types to valid visual encoding channels
- **Intent-Based Recommendations**: Recommends charts based on analytical purpose
- **Misleading Pattern Detection**: Identifies truncated axes, inappropriate chart types, and encoding issues
- **Validation Checklists**: Comprehensive pre-publication review items
- **DataFrame Integration**: Direct analysis from pandas DataFrames
- **Structured Output**: JSON-serializable results with full metadata

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Python API

```python
from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import (
    VisualizationRequest, ColumnInfo, DataType, AnalyticalIntent
)

# Initialize agent
agent = VisualizationAdvisorAgent()

# Define columns manually
columns = [
    ColumnInfo(
        name="region",
        data_type=DataType.NOMINAL,
        unique_count=5,
        total_count=1000,
        sample_values=["North", "South", "East", "West", "Central"]
    ),
    ColumnInfo(
        name="sales",
        data_type=DataType.CONTINUOUS,
        unique_count=950,
        total_count=1000,
        min_value=100.0,
        max_value=50000.0,
        has_negative=False
    )
]

# Create request
request = VisualizationRequest(
    columns=columns,
    intent=AnalyticalIntent.COMPARE_VALUES
)

# Get recommendations
result = agent.recommend(request)

# View results
print(f"Top recommendation: {result.recommendations[0].chart_type.value}")
print(f"Rationale: {result.recommendations[0].rationale}")
```

### DataFrame Integration

```python
import pandas as pd
from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import AnalyticalIntent

# Load your data
df = pd.read_csv("sales_data.csv")

# Initialize and run
agent = VisualizationAdvisorAgent()
result = agent.recommend_from_dataframe(
    df=df,
    columns=["region", "sales"],
    intent=AnalyticalIntent.COMPARE_VALUES
)

# Access recommendations
for rec in result.recommendations:
    print(f"Rank {rec.rank}: {rec.chart_type.value} (confidence: {rec.confidence})")
```

> **Note**: To run the included example script from the repository root without installing the package, set `PYTHONPATH` to the current directory:
> ```bash
> # Windows (PowerShell)
> $env:PYTHONPATH="."; python examples/basic_usage.py
>
> # Linux/Mac
> PYTHONPATH=. python examples/basic_usage.py
> ```

### Validate a Proposed Chart

```python
from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import ChartType, AnalyticalIntent

agent = VisualizationAdvisorAgent()

# Validate a pie chart proposal
result = agent.validate_chart(
    chart_type=ChartType.PIE,
    df=df,
    x_column="region",
    y_column="sales",
    intent=AnalyticalIntent.COMPARE_VALUES
)

if not result.is_valid:
    print("Visualization has issues:")
    for issue in result.issues:
        print(f"  [{issue.severity.value}] {issue.message}")
```

## CLI Usage

```bash
# Get recommendations
python -m visualization_advisor recommend sales_data.csv --intent compare_values

# Get recommendations for specific columns
python -m visualization_advisor recommend data.csv --columns region sales --intent compare_values

# Validate a proposed chart
python -m visualization_advisor validate data.csv --chart bar_vertical --x-column region --y-column sales

# Check for truncated axis issues
python -m visualization_advisor validate data.csv --chart bar_vertical --no-zero-baseline

# Output to file
python -m visualization_advisor recommend data.csv --output recommendations.json
```

## Architecture

```
visualization_advisor/
├── __init__.py          # Package exports
├── __main__.py          # CLI entry point
├── agent.py             # Main agent implementation
├── schemas.py           # Pydantic input/output schemas
├── exceptions.py        # Custom exceptions
├── engines/             # Core logic engines
│   ├── __init__.py
│   ├── recommender.py   # Recommendation engine
│   └── validator.py     # Validation engine
└── core/                # Shared utilities
    ├── __init__.py
    ├── logging.py       # Structured logging
    └── type_inference.py # Data type inference
```

## Constraints

This agent is designed with strict boundaries:

| ✅ Does                              | ❌ Does Not                    |
|--------------------------------------|--------------------------------|
| Map data types to encodings          | Generate or render charts      |
| Recommend charts for intents         | Apply styling or aesthetics    |
| Detect misleading patterns           | Modify or transform data       |
| Provide validation checklists        | Make domain-specific decisions |
| Produce structured reports           | Guess at missing information   |
| Log all operations                   | Prioritize beauty over accuracy|

## Key Design Decisions

1. **Accuracy Over Aesthetics**: Recommendations prioritize statistical validity and perception accuracy
2. **Pie Charts Disabled by Default**: Due to documented perceptual accuracy issues
3. **Zero Baseline Enforcement**: Bar charts require zero baseline for valid comparison
4. **Conservative Recommendations**: Prefers simpler, well-understood chart types

## Output Schema

### VisualizationResult
```json
{
  "request_id": "uuid",
  "recommendations": [
    {
      "rank": 1,
      "chart_type": "bar_horizontal",
      "confidence": 0.95,
      "encodings": [...],
      "rationale": "...",
      "strengths": [...],
      "limitations": [...],
      "guidance": [...]
    }
  ],
  "anti_patterns": [
    {
      "chart_type": "pie",
      "reason": "...",
      "severity": "warning"
    }
  ],
  "metadata": {...}
}
```

### ValidationResult
```json
{
  "request_id": "uuid",
  "is_valid": true,
  "overall_severity": "pass",
  "issues": [...],
  "checklist": {
    "data_integrity": [...],
    "axis_integrity": [...],
    "encoding_validity": [...],
    "accessibility": [...],
    "interpretability": [...]
  },
  "metadata": {...}
}
```

## Assumptions & Limitations

See [ASSUMPTIONS.md](./ASSUMPTIONS.md) for detailed documentation of assumptions, limitations, and known edge cases.

## Visualization Recommendation Tables

See [RECOMMENDATION_TABLES.md](./RECOMMENDATION_TABLES.md) for the complete mapping tables used by the agent.

## License

MIT License - Open Source
