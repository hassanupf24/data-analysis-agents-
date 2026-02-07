# EDA Narrator Agent

A modular, deterministic AI agent for performing structured exploratory data analysis (EDA). This agent produces evidence-based analytical reports with strict separation of observed facts from interpretations.

## Key Features

- **Deterministic & Reproducible**: Same input always produces same output with full reproducibility metadata
- **Evidence-Based**: Every claim references a specific statistic
- **No Speculation**: Clear separation of facts from interpretations
- **No Causal Claims**: Correlation is never presented as causation
- **Structured Output**: Machine-readable JSON artifacts plus analytical summaries
- **Comprehensive Logging**: Full audit trail for traceability

## Scope

### In Scope (EDA Only)

| Analysis | Description |
|----------|-------------|
| Descriptive Statistics | Central tendency, spread, percentiles, variability |
| Distribution Diagnostics | Normality tests, skewness, kurtosis classification |
| Correlation Analysis | Pearson, Spearman, Kendall (numeric columns only) |

### Out of Scope

- Predictive modeling or feature engineering
- Data cleaning or transformation
- Causal inference
- Visualization generation
- Domain-specific interpretation

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or install as package
pip install -e .
```

## Quick Start

### Python API

```python
from eda_narrator import EDANarratorAgent, EDARequest, EDAConfig

# Initialize agent
agent = EDANarratorAgent(verbose=True)

# Create request
request = EDARequest(
    file_path="data.csv",
    dataset_name="My Dataset",
    config=EDAConfig(
        correlation_method="spearman",
        normality_alpha=0.05
    )
)

# Run analysis
result = agent.analyze(request)

# Access results
print(f"Rows: {result.descriptive_report.total_rows}")
print(f"Key findings: {result.summary.key_findings}")

# Export to JSON
with open("results.json", "w") as f:
    f.write(result.to_json(indent=2))
```

### Command Line

```bash
# Basic analysis
python -m eda_narrator data.csv

# With custom output
python -m eda_narrator data.csv -o results.json

# Spearman correlation
python -m eda_narrator data.csv --correlation-method spearman

# Skip distribution analysis
python -m eda_narrator data.csv --no-distribution

# Verbose with JSON logging
python -m eda_narrator data.csv -v --json-log
```

## Output Structure

```json
{
  "metadata": {
    "analysis_id": "uuid",
    "analysis_start_utc": "2024-01-01T00:00:00Z",
    "duration_seconds": 1.234,
    "data_hash": "sha256_hash",
    "agent_version": "1.0.0",
    "python_version": "3.11.0",
    "pandas_version": "2.0.0"
  },
  "descriptive_report": {
    "total_rows": 1000,
    "total_columns": 10,
    "numeric_stats": [...],
    "categorical_stats": [...]
  },
  "distribution_report": {
    "columns_analyzed": 5,
    "diagnostics": [...],
    "columns_approximately_normal": 3
  },
  "correlation_report": {
    "method": "pearson",
    "correlation_matrix": {...},
    "strong_correlations": [...]
  },
  "summary": {
    "observed_facts": [...],
    "interpretations": [...],
    "assumptions": [...],
    "limitations": [...],
    "key_findings": [...]
  }
}
```

## Configuration Options

| Option | Default | Description |
|--------|---------|-------------|
| `compute_descriptive` | `True` | Compute descriptive statistics |
| `compute_distribution` | `True` | Compute distribution diagnostics |
| `compute_correlation` | `True` | Compute correlation analysis |
| `correlation_method` | `"pearson"` | Correlation method (`pearson`, `spearman`, `kendall`) |
| `correlation_threshold_strong` | `0.7` | Threshold for strong correlation |
| `normality_test` | `"shapiro"` | Normality test (`shapiro`, `dagostino`, `jarque_bera`) |
| `normality_alpha` | `0.05` | Significance level for normality test |
| `percentiles` | `[0.01, 0.05, ...]` | Percentiles to compute |

## Facts vs. Interpretations

The agent strictly separates:

### Observed Facts (Objective)
```json
{
  "statement": "Column 'price' is skewed to the right (skewness = 1.234)",
  "statistic_reference": "skewness",
  "statistic_value": 1.234
}
```

### Interpretations (Derived)
```json
{
  "statement": "Non-symmetric distributions may impact parametric methods",
  "supporting_facts": ["Column 'price' is skewed to the right..."],
  "confidence": "high",
  "caveats": ["Central Limit Theorem may mitigate this"]
}
```

## Assumptions & Limitations

The agent explicitly documents:

- **Assumptions**: What the analysis assumes (e.g., independence of observations)
- **Limitations**: What the analysis cannot determine (e.g., causation)
- **Caveats**: Important context for interpretation

## Integration with Other Agents

This agent produces structured outputs designed for consumption by downstream agents:

```python
# Pass EDA results to another agent
eda_result = eda_agent.analyze(request)

# Feature engineering agent can use distribution info
feature_request = FeatureRequest(
    eda_report=eda_result,
    target_column="price"
)
```

## Reproducibility

Every analysis includes:

- Unique analysis ID
- Data hash (SHA256)
- Start/end timestamps
- Agent version
- Full configuration used
- Environment versions (Python, Pandas, NumPy, SciPy)

## Architecture

```
eda_narrator/
├── __init__.py        # Public API exports
├── __main__.py        # CLI entry point
├── agent.py           # Main orchestrator
├── schemas.py         # Pydantic input/output schemas
├── exceptions.py      # Custom exceptions
├── narrator.py        # Summary generation (facts vs interpretations)
├── core/
│   ├── logging.py     # Structured logging
│   └── io.py          # Data loading utilities
└── analyzers/
    ├── descriptive.py # Descriptive statistics
    ├── distribution.py# Distribution diagnostics
    └── correlation.py # Correlation analysis
```

## License

MIT License
