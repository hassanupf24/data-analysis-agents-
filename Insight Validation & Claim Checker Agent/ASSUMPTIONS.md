# Assumptions and Design Decisions

This document details the explicit assumptions and design decisions made in the Insight Validation and Claim Checker Agent.

## Core Assumptions

### 1. Evidence Interpretation

| Assumption | Rationale |
|------------|-----------|
| Evidence descriptions are accurate | The agent trusts that evidence metadata (p-values, effect sizes, etc.) are correctly computed |
| Evidence-claim links are meaningful | When claims are linked to evidence via `related_claim_ids`, the link is assumed relevant |
| Statistical significance follows provided alpha | Default α = 0.05 unless configured otherwise |

### 2. Claim Interpretation

| Assumption | Rationale |
|------------|-----------|
| Claims are interpreted literally | No domain-specific inference is applied |
| Causal language implies causal claims | Words like "causes", "leads to", "due to" trigger causal classification |
| Quantitative assertions are explicit | Numbers in claims are matched to evidence numerically |

### 3. Causality Assessment

| Assumption | Rationale |
|------------|-----------|
| Correlation does not imply causation | By default, correlational evidence cannot support causal claims |
| Causation requires experimental evidence | Only evidence explicitly marked as from controlled studies supports causation |
| Observational data shows association only | Even strong correlations are treated as associational |

### 4. Evidence Strength

| Weight | Interpretation |
|--------|----------------|
| +1.0 | Explicitly linked evidence that supports |
| +0.5-0.9 | Implicitly matched evidence that supports |
| -0.5 to -1.0 | Evidence that contradicts |
| 0.0 | Neutral or irrelevant evidence |

## Design Decisions

### 1. Deterministic Classification

**Decision**: Use rule-based pattern matching for claim classification instead of ML models.

**Rationale**:
- Reproducibility: Same input always produces same output
- Auditability: Classification rules are explicit and inspectable
- No external dependencies: Works without API calls or ML inference
- Stage 1 requirement: No proprietary models

**Trade-off**: May miss nuanced classifications that ML would catch.

### 2. Evidence-First Logic

**Decision**: Claims are only supported if explicit evidence is provided.

**Rationale**:
- Prevents speculation beyond data
- Makes validation traceable
- Conservative approach suitable for professional analysis

**Trade-off**: May flag valid claims as unsupported if evidence wasn't provided.

### 3. Immutable Schemas

**Decision**: All Pydantic models use `frozen=True`.

**Rationale**:
- Prevents accidental modification of validation results
- Ensures consistency in logging and auditing
- Supports reproducibility requirements

**Trade-off**: Slight performance overhead for creating new instances.

### 4. Conservative Causality Standards

**Decision**: Require experimental evidence for causal claims to be fully supported.

**Rationale**:
- Causation is frequently over-claimed in analysis
- Distinguishing correlation from causation is a key responsibility
- Professional analysts should use precise language

**Trade-off**: Legitimate causal inferences from observational studies may be flagged.

### 5. No Claim Generation

**Decision**: The agent never generates new claims or revisions—only guidance.

**Rationale**:
- Constraint explicitly stated in requirements
- Prevents introduction of agent-generated language into reports
- Keeps responsibility with the analyst

**Trade-off**: Analyst must manually revise flagged claims.

### 6. Structured Output Only

**Decision**: All output is structured JSON, not prose.

**Rationale**:
- Enables downstream processing by other agents
- Supports automated pipelines
- Reproducible and parseable

**Trade-off**: Less immediately human-readable than narrative output.

## Uncertainty Handling

### When Uncertain

The agent handles uncertainty explicitly:

1. **Confidence levels**: Each assessment includes HIGH/MEDIUM/LOW/UNABLE confidence
2. **Caveats**: Specific caveats are attached to each claim result
3. **Alternative interpretations**: Listed when evidence is ambiguous
4. **Limitations**: Global limitations are included in every report

### What The Agent Does NOT Do When Uncertain

- Does not guess or speculate
- Does not soften negative findings
- Does not assume missing evidence exists
- Does not infer domain knowledge

## Validation Thresholds

### Statistical Significance

| Threshold | Interpretation |
|-----------|----------------|
| p < 0.05 (default) | Statistically significant |
| p < 0.01 | Highly significant |
| p ≥ 0.05 | Not significant |

### Correlation Strength

| Threshold | Interpretation |
|-----------|----------------|
| |r| < 0.3 | Weak/no correlation |
| 0.3 ≤ |r| < 0.7 | Moderate correlation |
| |r| ≥ 0.7 | Strong correlation |

### Support Level Criteria

| Level | Criteria |
|-------|----------|
| Strongly supported | weight ≥ 0.7, support ratio ≥ 80% |
| Moderately supported | weight ≥ 0.4, support ratio ≥ 60% |
| Weakly supported | weight > 0, any support |
| Unsupported | No supporting evidence |
| Contradicted | weight < -0.5 |

## Scope Boundaries

### In Scope

- Validating explicit claims against provided evidence
- Classifying claim types
- Assessing support strength
- Flagging potential issues
- Distinguishing correlation from causation
- Generating structured reports

### Out of Scope

- Executing statistical analyses
- Accessing underlying datasets
- Making domain-specific judgments
- Generating new claims or hypotheses
- Recommending specific statistical tests
- Visualizing results
- Training or updating models
