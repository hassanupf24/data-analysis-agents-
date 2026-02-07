# Assumptions & Known Limitations

This document explicitly states all assumptions made by the Visualization Recommendation & Validation Agent and its known limitations.

## Assumptions

### Data Type Inference Assumptions

1. **Pandas Types as Baseline**: Column type inference is based on pandas dtype detection
2. **Column Naming Conventions**: Geographic columns are identified by keyword matching (e.g., "latitude", "region")
3. **Ordinal Detection**: Ordinal categories are detected by pattern matching against common ordinal phrases
4. **High Cardinality Threshold**: >20 unique values or >50% unique ratio is considered high cardinality
5. **Identifier Detection**: Columns with 100% unique values and sequential integers are assumed to be identifiers

### Visualization Mapping Assumptions

1. **Perceptual Ranking (Cleveland & McGill)**:
   - Position along a common scale is most accurate
   - Length is highly accurate for comparison
   - Angle and area are less accurate (pie chart penalty)
   - Color hue is categorical only, not quantitative

2. **Intent Alignment**:
   - SHOW_TREND assumes temporal or sequential X-axis
   - COMPARE_VALUES assumes categorical grouping
   - SHOW_CORRELATION assumes two continuous variables
   - SHOW_DISTRIBUTION assumes a single continuous variable

3. **Chart Type Constraints**:
   - Bar charts require zero baseline for valid comparison
   - Line charts require ordered X-axis (temporal or ordinal)
   - Scatter plots require numeric X and Y axes
   - Pie charts limited to ≤7 slices for perceptual accuracy

### Validation Assumptions

1. **Zero Baseline Rule**: Bar and area charts must start at zero; violations are ERROR severity
2. **Dual Axis Warning**: Dual Y-axes are always flagged as WARNING (subjective interpretation risk)
3. **Logarithmic Scale**: Always requires explicit labeling; checked for negative/zero values
4. **Color Encoding Limit**: >10 categorical colors exceed distinguishability threshold

## Known Limitations

### Technical Limitations

| Limitation | Description | Mitigation |
|------------|-------------|------------|
| **No Rendering** | Agent cannot verify actual chart appearance | Use validation output as guidance |
| **No Image Analysis** | Cannot analyze existing chart images | Requires manual input of chart properties |
| **No Domain Knowledge** | Cannot apply domain-specific visualization conventions | User should override for specialized fields |
| **Limited Chart Types** | Fixed set of supported chart types | New types require code extension |

### Analytical Limitations

| Limitation | Description | Impact |
|------------|-------------|--------|
| **No Multivariate Analysis** | Limited analysis of 4+ variable visualizations | Complex dashboards need manual review |
| **No Layout Optimization** | Cannot recommend chart placement or sizing | Layout is user responsibility |
| **No Animation** | Temporal animation not considered | Motion-based visualization not supported |
| **No Interaction Design** | Static charts only | Interactive features not validated |

### Perceptual Limitations

| Limitation | Description | Recommendation |
|------------|-------------|----------------|
| **Culture-Neutral** | Does not account for cultural reading direction | Consider RTL languages manually |
| **Standard Color Vision** | Colorblind check is optional, not default | Enable for public-facing charts |
| **Dense Data Blind** | Cannot determine optimal point density | User should test with full dataset |

## What This Agent Cannot Detect

1. **Semantic Misrepresentation**: Charts that are technically correct but mislead through context or labeling
2. **Cherry-Picking**: Selection of time periods or subsets to support a narrative
3. **Correlation vs Causation**: Cannot validate causal claims in annotations
4. **Aggregation Artifacts**: Simpson's paradox or ecological fallacy issues
5. **Missing Data Impact**: How excluded data points affect interpretation
6. **Cultural Misinterpretation**: How chart will be perceived in different contexts

## Validation Severity Definitions

### ERROR (Fundamentally Misleading)
Charts with ERROR-level issues are considered invalid and should not be published:
- Truncated bar chart axes
- Negative values in pie charts
- Non-numeric scatter plot axes
- Log scale with zero or negative values

### WARNING (May Mislead)
Charts with WARNING-level issues require careful consideration:
- Dual Y-axes
- High category count (>20 for bars)
- Pie charts with >7 slices
- Intent-chart type mismatches

### INFO (Suggestion)
Informational notes for potential improvement:
- Size encoding accuracy notes
- Colorblind accessibility reminders
- Log scale labeling reminders

### PASS (Validation OK)
The check passed without issues.

## Reproducibility Guarantees

The agent provides the following reproducibility guarantees:

1. **Deterministic Output**: Same input always produces identical output
2. **Version Tracking**: Agent version included in all metadata
3. **Timestamp Recording**: UTC timestamps for all operations
4. **Request IDs**: Unique identifiers for tracing
5. **Config Logging**: All configuration parameters logged

## Edge Cases

### Handled Edge Cases
- Empty datasets (0 rows) → Returns valid result with appropriate warnings
- Single-value columns → Handled as constant, limited chart options
- All-null columns → Flagged appropriately in column info
- Very high cardinality → Warned and score adjusted
- Mixed data types in column → Detected via pandas inference

### Unhandled Edge Cases
- Nested/hierarchical JSON columns → Not parsed, treated as object
- Very wide datasets (>1000 columns) → Performance may degrade
- Geographic coordinate columns → Detected by name only, not validated
- Custom categorical orderings → Not preserved, assumed alphabetical

## Theoretical Basis

This agent's recommendations are grounded in:

1. **Cleveland & McGill (1984)**: "Graphical Perception: Theory, Experimentation, and Application"
2. **Munzner (2014)**: "Visualization Analysis and Design"
3. **Heer & Bostock (2010)**: "Crowdsourcing Graphical Perception"
4. **Cairo (2016)**: "The Truthful Art"

Key principles applied:
- Encoding effectiveness rankings
- Pre-attentive visual processing
- Gestalt principles of perception
- Data-ink ratio maximization
