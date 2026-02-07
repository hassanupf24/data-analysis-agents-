# Evidence Summary Reference

This document describes the evidence summary output and how to interpret evidence utilization metrics.

## Structure

The `EvidenceSummary` provides insights into how evidence was used during validation:

```json
{
  "total_evidence_pieces": 8,
  "evidence_by_type": {
    "statistical_test": 3,
    "descriptive_statistic": 2,
    "correlation_analysis": 2,
    "aggregation": 1
  },
  "evidence_utilization": 0.875,
  "unused_evidence_ids": ["e7"],
  "evidence_quality_notes": [
    "1 evidence piece(s) not matched to any claim."
  ]
}
```

## Fields Explained

### total_evidence_pieces

Total number of evidence items provided in the validation request.

### evidence_by_type

Distribution of evidence across types:

| Type | Description |
|------|-------------|
| `statistical_test` | Results from statistical tests (t-test, ANOVA, chi-square, etc.) |
| `descriptive_statistic` | Summary statistics (mean, median, counts, etc.) |
| `correlation_analysis` | Correlation coefficients and tests |
| `regression_result` | Regression model outputs |
| `distribution_analysis` | Distribution characteristics |
| `aggregation` | Aggregated/grouped data |
| `visualization` | Chart/graph-based evidence |
| `sample_observation` | Individual data point observations |
| `external_reference` | References to external sources |

### evidence_utilization

Proportion of evidence that was matched to at least one claim:

| Value | Interpretation |
|-------|----------------|
| 1.0 | All evidence matched to claims |
| 0.8-0.99 | Most evidence utilized |
| 0.5-0.79 | Significant unused evidence |
| < 0.5 | More evidence than claims need |

### unused_evidence_ids

List of evidence IDs that were not matched to any claim. Common reasons:

1. Evidence relates to claims not included in the request
2. Variable names don't match between claims and evidence
3. Evidence is from a different analysis scope
4. Evidence was provided "just in case"

### evidence_quality_notes

Automated notes about evidence quality or gaps:

- Missing evidence for claims
- Unused evidence warnings
- Type distribution observations

## Interpreting Results

### High Utilization (≥ 0.9)

**Meaning**: Almost all evidence is being used.

**Implications**:
- Claims and evidence are well-aligned
- May need more evidence for comprehensive validation
- Consider if additional claims need evidence

### Moderate Utilization (0.6-0.89)

**Meaning**: Most evidence is used, some gaps.

**Implications**:
- Review unused evidence for relevance
- Check if claims are missing that should use this evidence
- Unused evidence may be for context/backup

### Low Utilization (< 0.6)

**Meaning**: Significant portion of evidence is unused.

**Implications**:
- Evidence may not match claim scope
- Claims may need explicit linking to evidence
- Evidence descriptions may need improvement
- Variable names may not align

## Evidence Type Best Practices

### For Descriptive Claims

Best evidence types:
- `descriptive_statistic`
- `aggregation`

Example:
```json
{
  "evidence_type": "descriptive_statistic",
  "descriptive": {
    "metric_name": "average_order_value",
    "value": 85.50,
    "unit": "USD"
  }
}
```

### For Comparative Claims

Best evidence types:
- `statistical_test`
- `descriptive_statistic` (with comparison)

Example:
```json
{
  "evidence_type": "statistical_test",
  "statistical": {
    "test_name": "Independent t-test",
    "statistic_value": 3.8,
    "p_value": 0.003
  }
}
```

### For Correlational Claims

Best evidence types:
- `correlation_analysis`
- `regression_result`

Example:
```json
{
  "evidence_type": "correlation_analysis",
  "correlation": {
    "variable_1": "price",
    "variable_2": "demand",
    "correlation_coefficient": -0.72,
    "p_value": 0.001
  }
}
```

### For Causal Claims

Required evidence types:
- `statistical_test` (from experimental design)
- Evidence indicating controlled conditions

Note: Correlation evidence is NOT sufficient for causal claims.

## Improving Evidence Matching

### 1. Use `related_claim_ids`

Explicitly link evidence to claims:

```json
{
  "evidence_id": "e1",
  "related_claim_ids": ["c1", "c2"],
  ...
}
```

### 2. Use Consistent Variable Names

If claim mentions "customer_age", evidence should use the same term:

**Claim**: "The average customer_age is 35"
**Evidence**: "customer_age statistics show mean of 35"

### 3. Include Context in Descriptions

Evidence descriptions should mention claim-relevant terms:

```json
{
  "description": "T-test comparing customer satisfaction between control and treatment groups"
}
```

### 4. Provide Complete Evidence

Include all relevant fields:

```json
{
  "statistical": {
    "test_name": "Independent t-test",
    "statistic_value": 4.5,
    "p_value": 0.002,
    "effect_size": 0.8,
    "sample_size": 200,
    "confidence_interval": [0.3, 0.9]
  }
}
```

## Example Analysis

Given this evidence summary:

```json
{
  "total_evidence_pieces": 5,
  "evidence_by_type": {
    "statistical_test": 2,
    "correlation_analysis": 3
  },
  "evidence_utilization": 0.6,
  "unused_evidence_ids": ["e3", "e5"]
}
```

**Analysis**:
- 5 evidence pieces provided
- Heavy on correlation evidence (3/5)
- 40% of evidence unused
- 2 specific pieces (e3, e5) didn't match

**Recommendations**:
1. Check if e3 and e5 should link to claims
2. If claims are causal, correlation evidence may not suffice
3. Consider adding explicit `related_claim_ids`
4. Review variable naming consistency
