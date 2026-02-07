# Data Drift & Dataset Comparison Agent

## Overview
This agent is a specialized module for detecting statistical drift and schema changes between two datasets (a reference baseline and a current batch). It is designed for Stage 1 (Open Source, Local, Deterministic) analysis pipelines.

## Features
- **Schema Validation**: Detects added/removed columns and type mismatches.
- **Drift Detection**:
  - **Numerical**: Uses Kolmogorov-Smirnov (KS) Test for significance and Population Stability Index (PSI) for magnitude.
  - **Categorical**: Uses Chi-Square Test and PSI.
- **Risk Assessment**: Classifies drift risk as Low, Medium, High, or Critical based on the ratio of drifted columns and schema violations.
- **Conservative Approach**: Flags drift only when both statistical significance (p-value) and effect size (PSI) thresholds are breached to minimize false alarms.

## Usage

```python
import pandas as pd
from drift_agent.agent import DriftAgent

# 1. Initialize Agent
agent = DriftAgent()

# 2. Load Data
ref_df = pd.read_csv("training_data.csv")
cur_df = pd.read_csv("production_data_batch.csv")

# 3. Run Analysis
report = agent.run(ref_df, cur_df)

# 4. Inspect Results
print(f"Risk Level: {report.risk_assessment}")
print(f"Summary: {report.summary_text}")

for col in report.column_drifts:
    if col.drift_detected:
        print(f"Drift detected in {col.column_name} (Metric: {col.drift_metrics[0].score})")
```

## Configuration
Thresholds are currently hardcoded for conservative estimation:
- **Numerical Drift**: KS P-Value < 0.05 AND PSI > 0.1
- **Categorical Drift**: PSI > 0.2

## Architecture
- `agent.py`: Orchestrates the check.
- `schemas.py`: Pydantic models for strict input/output contracts.
- `stats.py`: Pure functions for statistical tests.
- `core.py`: Base agent and logging utilities.

## Constraints & Limitations
- **No Causal Inference**: The agent detects *that* data changed, not *why*.
- **Sample Size**: Extremely small samples (<50 rows) may yield unstable p-values.
- **Independence**: Statistical tests assume independent samples (row-wise). Time-series autocorrelation is not explicitly modeled in this version.
