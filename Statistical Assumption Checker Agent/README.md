# Statistical Assumption Checker Agent

A modular, open-source AI agent for validating statistical assumptions before analysis.

## Features
- **Deterministic Validation**: Runs specific diagnostic tests based on analysis type.
- **Structured Output**: Returns JSON reports with Pydantic-validated schemas.
- **Audit Logging**: Every check logic is transparent.
- **Stage 1 Compliance**: No paid APIs, Python only, no final analysis execution.

## Supported Analyses & Checks

| Analysis Type | Assumptions Checked |
|---|---|
| **Independent T-Test** | Normality (Shapiro/Example), Homogeneity of Variance (Levene), Sample Size |
| **One-Way ANOVA** | Normality of Groups, Homogeneity of Variance (Levene) |
| **Linear Regression** | Target Normality (Pre-check), Linearity (Correlation), Outliers (IQR) |

## Usage

### Python

```python
from statistical_assumption_checker import AssumptionCheckerAgent

# 1. Prepare Data
data = [
    {"score": 10.5, "group": "A"},
    {"score": 12.1, "group": "A"},
    # ...
]

# 2. Configure Input
payload = {
    "analysis_type": "t_test_ind",
    "data": data,
    "variables": {
        "target": "score",
        "group": "group"
    },
    "config": {"alpha": 0.05}
}

# 3. Run Agent
agent = AssumptionCheckerAgent()
report = agent.run(payload)

# 4. Inspect Report
print(report['overall_status']) # PASS / WARNING
print(report['implications'])
```

## Architecture
- `agent.py`: Orchestrates the validation logic.
- `diagnostics.py`: Contains the raw statistical tests (using `scipy.stats`).
- `schemas.py`: Defines the strict input/output contracts.

## Limitations
- **Regression**: Does not check normality of *residuals* as it does not fit the model. Checks target distribution as a proxy.
- **Independence**: Cannot be statistically verified without study design metadata; assumes independence or relies on user logic.
