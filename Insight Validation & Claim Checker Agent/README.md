# Insight Validation and Claim Checker Agent

A deterministic, evidence-first AI agent for validating analytical claims against data. This agent evaluates whether claims are adequately supported by evidence, distinguishes correlation from causation, and flags unsupported or overstated assertions.

## Overview

The Insight Validation Agent is designed for professional data analysts who need to ensure that analytical reports contain only well-supported claims. It provides:

- **Evidence-first validation**: Claims are only supported if explicit evidence is provided
- **Causality distinction**: Automatically detects when causal language is used without causal evidence
- **Overstatement detection**: Flags claims that use absolute language without proportional support
- **Structured output**: All results are in machine-readable JSON format
- **Reproducibility**: Full logging, input hashes, and metadata for audit trails

## Installation

```bash
# From the project directory
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Quick Start

```python
from insight_validation_agent import (
    InsightValidationAgent,
    ValidationRequest,
    ClaimInput,
    EvidenceInput,
    EvidenceType,
)
from insight_validation_agent.schemas import StatisticalEvidence

# Initialize the agent
agent = InsightValidationAgent()

# Define claims to validate
claims = [
    ClaimInput(
        claim_id="c1",
        claim_text="Sales increased by 25% after the marketing campaign."
    )
]

# Define supporting evidence
evidence = [
    EvidenceInput(
        evidence_id="e1",
        evidence_type=EvidenceType.STATISTICAL_TEST,
        description="T-test comparing sales before/after campaign",
        related_claim_ids=["c1"],
        statistical=StatisticalEvidence(
            test_name="Independent t-test",
            statistic_value=4.5,
            p_value=0.002,
            effect_size=0.75
        )
    )
]

# Create request and validate
request = ValidationRequest(claims=claims, evidence=evidence)
result = agent.validate(request)

# Check results
print(f"Claim supported: {result.claim_results[0].is_supported}")
print(f"Support level: {result.claim_results[0].assessment.support_level.value}")
```

## Features

### Claim Types Detected

The agent automatically classifies claims into six types:

| Type | Description | Example |
|------|-------------|---------|
| `descriptive` | Describes what is in the data | "The average age is 35 years" |
| `comparative` | Compares groups or time periods | "Q4 revenue was 20% higher than Q3" |
| `correlational` | Suggests association between variables | "Price is correlated with demand" |
| `causal` | Implies cause-effect relationship | "The campaign caused sales to increase" |
| `predictive` | Makes predictions about future | "Revenue will exceed $1M next quarter" |
| `prescriptive` | Recommends actions | "Companies should invest in retention" |

### Support Levels

Claims are assessed on a six-level scale:

| Level | Meaning |
|-------|---------|
| `strongly_supported` | Multiple high-quality evidence pieces align |
| `moderately_supported` | Good evidence support with minor gaps |
| `weakly_supported` | Some evidence but limited or indirect |
| `unsupported` | No matching evidence found |
| `contradicted` | Evidence contradicts the claim |
| `insufficient_evidence` | Cannot assess due to lack of evidence |

### Flags Raised

The agent can raise various flags:

| Flag | Severity | Description |
|------|----------|-------------|
| `unsupported_claim` | error/warning | Claim lacks evidence |
| `overstated_claim` | warning | Claim language stronger than evidence |
| `correlation_as_causation` | error/warning | Causal language with correlational evidence |
| `cherry_picking` | warning | Contradicting evidence ignored |
| `sample_size_concern` | warning | Small sample size noted |
| `confounding_ignored` | warning | Potential confounders not addressed |

## Command-Line Interface

```bash
# Validate claims from a JSON file
insight-validate input.json

# Save results to file
insight-validate input.json -o results.json

# Enable verbose logging
insight-validate input.json -v

# Use JSON-formatted logs
insight-validate input.json --json-logs
```

### Input JSON Format

```json
{
  "claims": [
    {
      "claim_id": "c1",
      "claim_text": "The average customer age is 35 years."
    }
  ],
  "evidence": [
    {
      "evidence_id": "e1",
      "evidence_type": "descriptive_statistic",
      "description": "Customer age analysis",
      "related_claim_ids": ["c1"],
      "descriptive": {
        "metric_name": "average_age",
        "value": 35.2,
        "unit": "years"
      }
    }
  ]
}
```

## Architecture

```
insight_validation_agent/
├── __init__.py          # Package exports
├── agent.py             # Main agent orchestrator
├── schemas.py           # Pydantic input/output schemas
├── classifiers.py       # Claim type classification
├── evidence_mapper.py   # Evidence-to-claim mapping
├── validators.py        # Claim validation logic
├── cli.py               # Command-line interface
├── exceptions.py        # Custom exceptions
└── core/
    ├── __init__.py
    └── logging.py       # Structured logging
```

## Output Structure

The agent produces a `ValidationReport` with:

- **metadata**: Validation ID, timestamps, input hash, agent version
- **claim_results**: Per-claim validation results
- **validation_table**: Tabular summary of all claims
- **evidence_summary**: Evidence utilization statistics
- **overall_assessment**: Narrative summary
- **critical_issues**: Most important problems found
- **recommendations**: Actionable next steps
- **assumptions**: Assumptions made during validation
- **limitations**: Known limitations of the validation

## Constraints

This agent adheres to strict constraints:

1. **No new claims**: The agent never generates new claims
2. **No softening**: Negative results are not softened or hidden
3. **Evidence-first**: Only explicit evidence is considered
4. **Correlation ≠ causation**: Clearly distinguishes the two
5. **Deterministic**: Same input always produces same output

## Limitations

- Cannot verify the correctness of underlying statistical analyses
- Cannot access the underlying dataset directly
- Cannot detect all forms of statistical misinterpretation
- Text-based claim parsing may miss nuanced interpretations
- Cannot assess domain-specific validity of claims

## API Reference

### InsightValidationAgent

```python
class InsightValidationAgent:
    def __init__(
        self,
        logger: Optional[ValidationLogger] = None,
        verbose: bool = False,
        json_logging: bool = False
    ):
        """Initialize the agent."""
    
    def validate(self, request: ValidationRequest) -> ValidationReport:
        """Validate claims against evidence."""
```

### ValidationRequest

```python
class ValidationRequest(BaseModel):
    claims: List[ClaimInput]              # Required: Claims to validate
    evidence: List[EvidenceInput] = []    # Evidence to evaluate against
    config: ValidationConfig = ...        # Configuration options
    dataset_description: Optional[str]    # Description of source data
    sample_size: Optional[int]            # Total sample size
    request_id: Optional[str]             # Request identifier
```

### ValidationConfig

```python
class ValidationConfig(BaseModel):
    strict_mode: bool = True              # Require explicit evidence
    require_statistical_significance: bool = True
    default_alpha: float = 0.05           # Significance level
    min_sample_size_warning: int = 30     # Small sample threshold
    weak_correlation_threshold: float = 0.3
    strong_correlation_threshold: float = 0.7
```

## Examples

See the `examples/` directory for:

- `basic_usage.py`: Complete Python example
- `sample_request.json`: Example CLI input file

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=insight_validation_agent

# Run specific test file
pytest tests/test_agent.py -v
```

## License

MIT License

## Contributing

Contributions are welcome. Please ensure:

1. All tests pass
2. New features include tests
3. Code follows existing patterns
4. Documentation is updated
