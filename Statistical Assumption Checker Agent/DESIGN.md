# Statistical Assumption Checker Agent - Design Document

## 1. Overview
The Statistical Assumption Checker Agent is a specialized module designed to validate whether a dataset satisfies the necessary statistical assumptions for a specific analysis type. It provides deterministic, auditible, and structured feedback to data analysts.

## 2. Responsibilities
- Input: Dataset (DataFrame), Analysis Type, Target/Group columns.
- Logic: Select relevant assumptions -> Run diagnostic tests -> Evaluate results.
- Output: Structured report with pass/fail status, metrics (p-values, statistics), and implications.

## 3. Supported Analysis Types (Phase 1)
1. **Independent T-Test**
    - Assumptions: Normality (Shapiro-Wilk/D'Agostino), Homogeneity of Variance (Levene).
2. **One-Way ANOVA**
    - Assumptions: Normality of residuals, Homogeneity of Variance (Levene), Independence (Logical check/warning).
3. **Linear Regression (Simple/Multiple)**
    - Assumptions: Linearity (Pearson corr/scatter check), Normality of Residuals, Homoscedasticity (Breusch-Pagan), Multicollinearity (VIF).

## 4. Architecture
### File Structure
```
statistical_assumption_checker/
├── __init__.py
├── agent.py            # Main Agent class
├── schemas.py          # Pydantic input/output models
├── diagnostics.py      # Statistical test implementations
├── reporting.py        # Logic to generate text/implications
└── utils.py            # Logging and helpers
```

### Schemas

**`AssumptionCheckInput`**
- `data`: List[Dict] or validation reference to data
- `analysis_type`: Enum (t_test_ind, anova_one_way, linear_regression)
- `columns`: specific columns for x, y, groups, covars.

**`DiagnosticResult`**
- `test_name`: str (e.g., "Shapiro-Wilk")
- `statistic`: float
- `p_value`: float
- `passed`: bool
- `threshold`: float (default 0.05)
- `message`: str

**`AssumptionReport`**
- `analysis_type`: str
- `overall_status`: str (PASS/FAIL/WARNING)
- `checks`: List[DiagnosticResult]
- `implications`: List[str]
- `recommendations`: List[str]

## 5. Implementation Details
- **Libraries**: `scipy.stats`, `statsmodels.stats`, `pandas`, `numpy`.
- **Handling Small Samples**: Explicit warnings if N < 30 (Central Limit Theorem nuance).
- **Strictness**: Configurable alpha (default 0.05).

## 6. Constraints
- No visualization generation in this stage (Stage 1).
- No automatic data transformation (just recommendation).
