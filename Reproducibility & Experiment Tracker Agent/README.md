# Reproducibility & Experiment Tracker Agent

A lightweight, purely Python-based agent designed to enforce reproducibility for professional data analysis workflows. 
It tracks environment state, data versions, and configuration parameters to generate a signed "Reproducibility Report".

## Features

- **Automatic Context Capture**: Logs git commit, uncommitted changes, OS, Python version, and installed packages.
- **Data Versioning**: Hashes input files (SHA256) to ensure the exact same data is used.
- **Configuration Tracking**: Validates experimental parameters and ensures random seeds are set.
- **Risk Assessment**: Automatically identifies reproducibility risks (e.g., "Dirty Git State", "Missing Random Seed").
- **Audit Reports**: Generates a structured JSON report with a "Completeness Score".

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```python
from reproducibility_tracker import ReproducibilityTracker

# 1. Initialize
tracker = ReproducibilityTracker("my_experiment_v1")

# 2. Track Data
tracker.track_dataset("data/raw.csv", description="Initial dataset")

# 3. Track Config
tracker.track_config({"learning_rate": 0.01, "random_seed": 42})

# 4. Log Steps
tracker.log_step("Preprocessing", {"status": "success"})
tracker.log_step("Training", {"accuracy": 0.92})

# 5. Generate Report
report_path = tracker.generate_report()
print(f"Report saved to {report_path}")
```

## Output Structure

The agent produces a JSON report containing:
- `system_info`: OS/CPU/Memory/Python version.
- `git_info`: Branch, Commit Hash, Dirty status.
- `datasets`: List of inputs with SHA256 hashes.
- `configuration`: Parameters used.
- `issues`: List of detected risks (CRITICAL, HIGH, MEDIUM).
- `completeness_score`: 0.0 to 1.0 metric of reproducibility.

## Architecture

- **`schemas.py`**: Pydantic models defining the strict output format.
- **`core.py`**: Main logic for tracking and risk assessment.
- **`utils.py`**: Helpers for hashing and system introspection.

## Compliance
This agent follows the "Stage 1" strict no-magic policy:
- No external APIs.
- No auto-execution (passive tracking).
- No file modification (read-only).
