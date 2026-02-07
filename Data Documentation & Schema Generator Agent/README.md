# Data Documentation & Schema Generator Agent

This agent automatically inspects pandas DataFrames and generates comprehensive technical documentation, data dictionaries, and schema validation reports.

## Features
- **Automated Type Inference**: Detects Numerical, Categorical, Datetime, and unique Identifier columns.
- **Ambiguity Detection**: Flags mixed types, constant columns, and empty columns.
- **Primary Key Discovery**: Identifies columns that are 100% unique and non-null.
- **Structured Output**: Produces both valid JSON (Pydantic schema) and human-readable Markdown reports.
- **Safe**: Does not rename columns or guess business logic.

## Usage

### basic Usage
```python
import pandas as pd
from src.agent import DataDocumentationAgent

df = pd.read_csv("your_data.csv")
agent = DataDocumentationAgent()

result = agent.run(df, dataset_name="My Dataset")

# Save outputs
agent.save_artifacts(result, output_dir="./docs")
```

### Outputs
The agent generates:
1. `data_dictionary.json`: A machine-readable schema definition.
2. `data_documentation.md`: A formulated Markdown report suitable for sharing with teams.

## Structure
- `src/agent.py`: Main entry point.
- `src/analyzer.py`: Logic for statistical profiling and type inference.
- `src/reporter.py`: Markdown generation logic.
- `src/schemas.py`: Pydantic models for strict output validation.
