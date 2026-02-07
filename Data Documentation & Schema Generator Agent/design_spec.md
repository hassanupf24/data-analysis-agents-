# Data Documentation & Schema Generator Agent - Design Spec

## Overview
This agent acts as an automated technical writer for datasets. It inspects raw dataframes and produces a rigorous "Data Dictionary" and "Documentation Report" without making unsafe semantic guesses. It focuses on structural truth, statistical properties, and quality warnings.

## Architecture

```
src/
├── __init__.py
├── schemas.py       # Pydantic models defining the Output
├── analyzer.py      # Core logic for statistical inference and type detection
├── reporter.py      # Generates Markdown/Human-readable docs
└── agent.py         # Main entry point class
```

## Data Structures (Pydantic)

### `ColumnProfile`
- `name`: str
- `inferred_type`: str (Numerical, Categorical, Datetime, Text, ID-Candidate, Mixed/Unknown)
- `python_type`: str
- `completeness`: float (0.0 - 1.0)
- `unique_count`: int
- `unique_ratio`: float
- `sample_values`: List[Any]
- `stats`: Dict[str, Any] (Min, Max, Mean, Mode, etc.)
- `warnings`: List[str] (e.g., "High cardinality", "Constant value", "Mixed types detected")

### `DatasetDocumentation`
- `row_count`: int
- `column_count`: int
- `memory_usage_bytes`: int
- `columns`: Dict[str, ColumnProfile]
- `primary_key_candidates`: List[str] (Columns that are 100% unique and complete)
- `ambiguous_columns`: List[str] (Columns requiring user attention)

## Logic & Rules

### 1. Infer Structural Properties (Data Only)
- **Type Inference**:
    - If numeric but unique ratio > 0.9 and likely sequential or random -> Mark as `ID-Candidate`.
    - If string/object but unique ratio < 0.05 -> Mark as `Categorical`.
    - If string matches regex for ISO dates -> Mark as `Datetime`.
    - Else -> Standard types.

### 2. Identify Identifier Candidates
- Criteria: No nulls AND Unique count == Row count.

### 3. Flag Ambiguous Columns
- "Object" columns that can't be parsed as dates or categories.
- Columns with > 0% but < 100% nulls (needs explanation).
- Constant columns (only 1 unique value).

### 4. Explicit Uncertainty
- If a column is "Object" type but contains numbers and strings, flag as "Mixed Types / Unclean".

## Output Formats
1. **JSON**: Full machine-readable dump.
2. **Markdown**: A clean, readable report for the "Deliverables" requirement.

## External Dependencies
- `pandas`: For efficient data traversal.
- `pydantic`: For schema validation.
- `numpy`: For numerical ops.

## Limitations
- Does not guess column names (e.g., won't rename "col1" to "User_ID").
- Does not infer "Business Logic" (won't say "This is revenue", just "Positive float with 2 decimal places").
