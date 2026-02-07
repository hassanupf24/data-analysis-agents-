# 🔬 Data Analysis Agents

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen.svg)
![Agents](https://img.shields.io/badge/Agents-10-orange.svg)

**A comprehensive collection of modular, deterministic, and production-ready AI agents for professional data analysis.**

[Features](#-features) • [Installation](#-installation) • [Agents](#-agents-overview) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [Contributing](#-contributing)

</div>

---

## 📖 Overview

This repository contains a suite of **10 specialized AI agents** designed for end-to-end data analysis workflows. Each agent is built following strict principles:

- ✅ **Deterministic & Reproducible**: Same input always produces the same output
- ✅ **Auditable**: Full logging and metadata for traceability
- ✅ **Modular**: Single responsibility per agent
- ✅ **Evidence-Based**: Every claim is backed by statistics
- ✅ **Production-Ready**: Robust error handling and structured outputs

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 🔍 **Data Quality Auditing** | Comprehensive dataset inspection and quality assessment |
| 📊 **Exploratory Data Analysis** | Automated EDA with structured narratives |
| 📈 **Statistical Analysis** | Assumption checking and validation |
| 🔄 **Data Drift Detection** | Dataset comparison and change monitoring |
| 📝 **Documentation Generation** | Automatic schema and data dictionary creation |
| 🛠️ **Feature Engineering** | Intelligent feature recommendations |
| ✅ **Insight Validation** | Claim verification and evidence mapping |
| 📉 **Visualization Recommendations** | Context-aware chart suggestions |
| 🔬 **Method Selection** | Analytical approach planning |
| 📋 **Experiment Tracking** | Reproducibility and lineage management |

---

## 📦 Agents Overview

### 1. 📊 Data Quality Auditor Agent
Performs comprehensive dataset quality auditing including:
- Schema inspection and validation
- Missing value analysis and patterns
- Duplicate detection (exact and near-duplicates)
- Type consistency checking
- Outlier detection (IQR, Z-score, MAD)

### 2. 📈 Exploratory Data Analysis (EDA) Narrator Agent
Generates structured EDA reports with:
- Descriptive statistics and summaries
- Distribution diagnostics and normality testing
- Correlation analysis (Pearson, Spearman, Kendall)
- Clear separation of facts vs. interpretations

### 3. 📐 Statistical Assumption Checker Agent
Validates statistical assumptions including:
- Normality testing
- Homoscedasticity checks
- Independence verification
- Sample size adequacy assessment

### 4. 🔄 Data Drift & Dataset Comparison Agent
Detects meaningful changes between datasets:
- Schema comparison and evolution tracking
- Distribution shift detection
- Categorical composition analysis
- Statistical significance testing

### 5. 📝 Data Documentation & Schema Generator Agent
Automatically creates documentation:
- Data dictionary generation
- Identifier candidate detection
- Ambiguous column flagging
- Machine-readable schema output

### 6. 🛠️ Feature Engineering Advisor Agent
Provides intelligent feature recommendations:
- Transformation suggestions
- Encoding recommendations
- Feature interaction proposals
- Domain-agnostic engineering tips

### 7. ✅ Insight Validation & Claim Checker Agent
Validates analytical claims:
- Evidence mapping and verification
- Statistical backing assessment
- Confidence scoring
- Claim classification

### 8. 📉 Visualization Recommendation & Validation Agent
Suggests appropriate visualizations:
- Chart type recommendations
- Data-to-visual mapping
- Accessibility considerations
- Best practices validation

### 9. 🔬 Analysis Planning & Method Selection Agent
Plans analytical approaches:
- Objective classification
- Dataset suitability assessment
- Method recommendations with justification
- Prerequisite identification

### 10. 📋 Reproducibility & Experiment Tracker Agent
Ensures reproducibility:
- Experiment logging and versioning
- Environment capture
- Lineage tracking
- Result archival

---

## 💻 Installation

### Prerequisites
- Python 3.11 or higher
- pip package manager

### Global Installation

```bash
# Clone the repository
git clone https://github.com/hassanupf24/data-analysis-agents-.git
cd data-analysis-agents-

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

### Per-Agent Installation

Each agent can be installed independently:

```bash
# Navigate to specific agent
cd "Data Quality Auditor Agent"

# Install agent-specific dependencies
pip install -r requirements.txt
```

---

## 🎯 Quick Start

### Python API

```python
# Data Quality Auditor Example
from data_quality_auditor import DataQualityAuditorAgent
from data_quality_auditor.schemas import AuditRequest

agent = DataQualityAuditorAgent()
request = AuditRequest(
    file_path="data/sample.csv",
    audit_config={"check_duplicates": True, "check_outliers": True}
)
result = agent.audit(request)
print(result.model_dump_json(indent=2))
```

```python
# EDA Narrator Example
from eda_narrator import EDANarratorAgent, EDARequest

agent = EDANarratorAgent(verbose=True)
request = EDARequest(file_path="data/sample.csv", dataset_name="Sales Data")
result = agent.analyze(request)
print(f"Key findings: {result.summary.key_findings}")
```

### Command Line

```bash
# Run Data Quality Audit
python -m data_quality_auditor audit data.csv --full --output report.json

# Run EDA Analysis
python -m eda_narrator data.csv -o eda_results.json -v
```

---

## 🏗️ Architecture

```
data-analysis-agents/
├── Analysis Planning & Method Selection Agent/
│   ├── src/
│   ├── examples/
│   ├── tests/
│   └── README.md
│
├── Data Documentation & Schema Generator Agent/
│   ├── src/
│   ├── examples/
│   └── README.md
│
├── Data Drift & Dataset Comparison Agent/
│   ├── src/
│   ├── examples/
│   └── README.md
│
├── Data Quality Auditor Agent/
│   ├── data_quality_auditor/
│   │   ├── agent.py
│   │   ├── schemas.py
│   │   ├── auditors/
│   │   └── core/
│   ├── examples/
│   ├── tests/
│   └── README.md
│
├── Exploratory Data Analysis (EDA) Narrator Agent/
│   ├── eda_narrator/
│   │   ├── agent.py
│   │   ├── schemas.py
│   │   ├── analyzers/
│   │   └── core/
│   ├── examples/
│   ├── tests/
│   └── README.md
│
├── Feature Engineering Advisor Agent/
│   ├── src/
│   ├── examples/
│   └── README.md
│
├── Insight Validation & Claim Checker Agent/
│   ├── src/
│   ├── examples/
│   ├── tests/
│   └── README.md
│
├── Reproducibility & Experiment Tracker Agent/
│   ├── src/
│   ├── examples/
│   └── README.md
│
├── Statistical Assumption Checker Agent/
│   ├── src/
│   ├── examples/
│   └── README.md
│
├── Visualization Recommendation & Validation Agent/
│   ├── src/
│   ├── examples/
│   ├── tests/
│   └── README.md
│
├── requirements.txt
└── README.md
```

---

## 🔧 Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `pandas` | ≥2.0.0 | Data manipulation and analysis |
| `numpy` | ≥1.24.0 | Numerical computing |
| `scipy` | ≥1.10.0 | Scientific computing and statistics |
| `pydantic` | ≥2.0.0 | Data validation and schemas |
| `structlog` | ≥23.0.0 | Structured logging |

---

## 📋 Design Principles

### 1. Single Responsibility
Each agent has one clear purpose and does it well.

### 2. Determinism
Given the same input and configuration, agents always produce identical output.

### 3. Auditability
Every operation is logged with full context for debugging and compliance.

### 4. Structured Output
All outputs are JSON-serializable with well-defined Pydantic schemas.

### 5. Read-Only Operations
Agents inspect data but never modify the source.

### 6. Evidence-Based Reporting
Every claim or finding references a specific statistic or observation.

---

## 🧪 Testing

```bash
# Run all tests
pytest

# Run tests for specific agent
cd "Data Quality Auditor Agent"
pytest tests/ -v

# Run with coverage
pytest --cov=. --cov-report=html
```

---

## 📄 Individual Agent Documentation

Each agent includes:
- **README.md**: Usage guide and examples
- **ASSUMPTIONS.md**: Documented assumptions and limitations
- **DESIGN.md**: Architectural decisions (where applicable)

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👥 Author

**Hassan** - [GitHub](https://github.com/hassanupf24)

---

## 🙏 Acknowledgments

- Built with Python and modern data science libraries
- Inspired by best practices in software engineering and MLOps
- Designed for professional data analysis workflows

---

<div align="center">

**⭐ Star this repository if you find it helpful!**

</div>
