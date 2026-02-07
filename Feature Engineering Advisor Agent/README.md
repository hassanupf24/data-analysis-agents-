# Feature Engineering Advisor Agent

This agent analyzes a dataset and recommends feature engineering strategies without modifying the data itself. It identifies feature types, detects potential leakage, and suggests transformations like encodings, scalings, and date extractions.

## Features
- **Type Inference**: Automatically detects Numerical, Categorical, Datetime, and Text features.
- **Leakage Detection**: Flags features with suspiciously high correlation to the target.
- **Strategic Recommendations**:
  - **Categorical**: Recommends One-Hot for low cardinality, Target/Ordinal encoding for high cardinality.
  - **Numerical**: Detects skewness (Log transform) and recommends scaling.
  - **Datetime**: Suggests component extraction.
- **Safety First**: Recommends dropping identifiers and constant columns.
- **Strict Schema**: Uses Pydantic for robust input/output validation.

## Usage

```python
import pandas as pd
from feature_engineering_advisor import FeatureEngineeringAdvisor, FeatureEngineeringRequest, ProblemType

# Load your data
df = pd.read_csv("data.csv")

# Define your request
request = FeatureEngineeringRequest(
    target_column="target",
    problem_type=ProblemType.CLASSIFICATION
)

# Run the advisor
advisor = FeatureEngineeringAdvisor()
response = advisor.run(df, request)

# View recommendations
for rec in response.recommendations:
    print(f"{rec.feature_name}: {rec.action} -> {rec.recommended_transformation}")
    print(f"Reason: {rec.rationale}")
```

## Architecture
- `agent.py`: Main entry point.
- `analyzers.py`: Logic for statistical analysis and leakage detection.
- `recommenders.py`: Heuristic logic for generating engineering advice.
- `schemas.py`: Pydantic models defining the API contract.
