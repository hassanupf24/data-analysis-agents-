# Claim Validation Table Reference

This document describes the claim validation output table structure and how to interpret results.

## Table Structure

The `ClaimValidationTable` provides a summary view of all validated claims:

```json
{
  "total_claims": 5,
  "supported_claims": 3,
  "unsupported_claims": 2,
  "flagged_claims": 2,
  "by_claim_type": {
    "descriptive": 2,
    "comparative": 1,
    "causal": 1,
    "correlational": 1
  },
  "by_support_level": {
    "strongly_supported": 1,
    "moderately_supported": 2,
    "unsupported": 1,
    "insufficient_evidence": 1
  },
  "by_flag_type": {
    "correlation_as_causation": 1,
    "unsupported_claim": 1
  },
  "rows": [...]
}
```

## Row Format

Each row in the validation table contains:

| Field | Type | Description |
|-------|------|-------------|
| `claim_id` | string | Unique identifier for the claim |
| `claim_type` | string | Detected or specified claim type |
| `support_level` | string | Assessment of evidence support |
| `is_supported` | boolean | Simple yes/no support indicator |
| `requires_revision` | boolean | Whether claim needs changes |
| `flag_count` | integer | Number of flags raised |
| `confidence` | string | Confidence in the assessment |

## Example Row

```json
{
  "claim_id": "claim_003",
  "claim_type": "causal",
  "support_level": "weakly_supported",
  "is_supported": false,
  "requires_revision": true,
  "flag_count": 1,
  "confidence": "medium"
}
```

## Interpreting Results

### Support Level Meanings

| Level | Interpretation | Action |
|-------|---------------|--------|
| `strongly_supported` | Claim is well-supported | No action needed |
| `moderately_supported` | Good support, minor gaps | Review if critical |
| `weakly_supported` | Limited support | Consider revision |
| `unsupported` | No matching evidence | Provide evidence or remove |
| `contradicted` | Evidence contradicts | Must revise or remove |
| `insufficient_evidence` | Cannot assess | Provide evidence |

### Flag Count Interpretation

| Count | Meaning |
|-------|---------|
| 0 | No issues detected |
| 1-2 | Minor issues, review recommended |
| 3+ | Significant issues, revision required |

### Confidence Level

| Level | Meaning |
|-------|---------|
| `high` | Clear evidence, reliable assessment |
| `medium` | Some ambiguity, reasonable assessment |
| `low` | Significant uncertainty |
| `unable` | Cannot determine with available data |

## Aggregation Metrics

### Claim Type Distribution

Shows how claims are distributed across types. Use this to:

- Identify if your analysis makes too many causal claims
- Check balance between descriptive and inferential claims
- Spot potential overuse of predictive claims

### Support Level Distribution

Shows the distribution of support levels. Use this to:

- Quickly assess overall report quality
- Identify proportion of claims needing work
- Prioritize revision efforts

### Flag Type Distribution

Shows which types of issues are most common. Use this to:

- Identify systematic problems in the analysis
- Focus training on specific issue types
- Improve analysis methodology

## Example Summary Report

```
Claim Validation Summary
========================

Total Claims Evaluated: 10

By Support Level:
  ✓ Strongly Supported:    3 (30%)
  ✓ Moderately Supported:  4 (40%)
  ⚠ Weakly Supported:      1 (10%)
  ✗ Unsupported:           1 (10%)
  ✗ Insufficient Evidence: 1 (10%)

By Claim Type:
  Descriptive:    4
  Comparative:    3
  Correlational:  2
  Causal:         1

Flags Raised:
  correlation_as_causation:  1
  overstated_claim:          2
  unsupported_claim:         1

Action Items:
  - 3 claims require revision
  - 1 causal claim needs rewording
  - 2 claims need supporting evidence
```

## Using the Table Programmatically

```python
result = agent.validate(request)
table = result.validation_table

# Quick quality check
if table.unsupported_claims > 0:
    print(f"Warning: {table.unsupported_claims} unsupported claims")

# Find problematic claims
for row in table.rows:
    if row["requires_revision"]:
        print(f"Revise: {row['claim_id']}")

# Check for causation issues
if table.by_flag_type.get("correlation_as_causation", 0) > 0:
    print("Review causal language in claims")
```

## Best Practices

1. **Review all flagged claims** before publication
2. **Prioritize error-severity flags** over warnings
3. **Provide evidence for unsupported claims** or remove them
4. **Replace causal language** when only correlational evidence exists
5. **Use the confidence level** to gauge assessment reliability
6. **Address contradicted claims** immediately—they require revision
