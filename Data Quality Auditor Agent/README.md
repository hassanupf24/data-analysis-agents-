# Data Quality Auditor Agent

A deterministic, auditable, and reproducible Python agent for comprehensive dataset quality auditing.

## Overview

The **Data Quality Auditor Agent** performs read-only inspection of tabular datasets, producing structured audit reports suitable for downstream processing. It adheres to strict single-responsibility principles and provides full reproducibility through logging and metadata.

## Features

- **Schema Inspection**: Detect column names, data types, and structural properties
- **Missing Value Analysis**: Quantify nulls, blanks, and missing patterns per column
- **Duplicate Detection**: Identify exact duplicate rows and near-duplicates
- **Type Consistency Check**: Detect mixed types within columns
- **Outlier Detection**: Use robust statistical methods (IQR, Z-score, MAD)
- **Structured Output**: JSON-serializable audit reports with schemas

## Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

```python
from data_quality_auditor import DataQualityAuditorAgent
from data_quality_auditor.schemas import AuditRequest

# Initialize agent
agent = DataQualityAuditorAgent()

# Create audit request
request = AuditRequest(
    file_path="path/to/your/data.csv",
    delimiter=",",
    audit_config={
        "check_schema": True,
        "check_missing": True,
        "check_duplicates": True,
        "check_type_consistency": True,
        "check_outliers": True,
        "outlier_method": "iqr"  # or "zscore", "mad"
    }
)

# Run audit
result = agent.audit(request)

# Access structured results
print(result.model_dump_json(indent=2))
```

## CLI Usage

```bash
# Basic audit
python -m data_quality_auditor audit data.csv

# Full audit with all checks
python -m data_quality_auditor audit data.csv --full

# Output to JSON file
python -m data_quality_auditor audit data.csv --output report.json
```

## Architecture

```
data_quality_auditor/
├── __init__.py          # Package exports
├── __main__.py          # CLI entry point
├── agent.py             # Main agent implementation
├── schemas.py           # Pydantic input/output schemas
├── auditors/            # Individual audit modules
│   ├── __init__.py
│   ├── schema_auditor.py
│   ├── missing_auditor.py
│   ├── duplicate_auditor.py
│   ├── type_auditor.py
│   └── outlier_auditor.py
├── core/                # Shared utilities
│   ├── __init__.py
│   ├── logging.py
│   └── io.py
└── exceptions.py        # Custom exceptions
```

## Constraints

This agent is designed with strict boundaries:

| ✅ Does                          | ❌ Does Not                    |
|----------------------------------|--------------------------------|
| Read and inspect data            | Modify or clean data           |
| Detect quality issues            | Infer domain semantics         |
| Produce structured reports       | Generate visualizations        |
| Log all operations               | Train or apply ML models       |
| Support CSV, Excel, JSON, Parquet| Make predictions               |

## Output Schema

The agent produces a structured `AuditResult` containing:

- `metadata`: Audit timestamp, file info, reproducibility hash
- `schema_report`: Column names, types, constraints
- `missing_report`: Null counts and percentages per column
- `duplicate_report`: Duplicate row indices and counts
- `type_consistency_report`: Mixed-type columns and examples
- `outlier_report`: Outlier values with detection method used
- `summary`: High-level quality scores and flags

## Assumptions & Limitations

See [ASSUMPTIONS.md](./ASSUMPTIONS.md) for detailed documentation.

## License

MIT License - Open Source
