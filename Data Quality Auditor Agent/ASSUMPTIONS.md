# Assumptions & Known Limitations

This document explicitly states all assumptions made by the Data Quality Auditor Agent and its known limitations.

## Assumptions

### Data Format Assumptions

1. **Tabular Data**: Input data is assumed to be rectangular (rows × columns) tabular data
2. **File Encoding**: UTF-8 encoding is assumed unless explicitly specified
3. **Header Row**: CSV/Excel files are assumed to have a header row by default
4. **Delimiter**: CSV files use comma (`,`) as default delimiter
5. **Data Types**: Pandas-inferred types are used as the basis for type analysis

### Statistical Assumptions

1. **Outlier Detection (IQR Method)**:
   - Assumes approximately symmetric distribution
   - Uses 1.5 × IQR as default threshold (configurable)
   - Only applied to numeric columns

2. **Outlier Detection (Z-Score Method)**:
   - Assumes approximately normal distribution
   - Uses 3.0 as default threshold (configurable)
   - May not be appropriate for heavily skewed data

3. **Outlier Detection (MAD Method)**:
   - More robust to non-normal distributions
   - Uses median absolute deviation
   - Default threshold: 3.5 × MAD

4. **Missing Values**:
   - `None`, `NaN`, `NaT` are considered missing
   - Empty strings `""` are optionally treated as missing
   - Whitespace-only strings are optionally treated as missing

### Duplicate Detection Assumptions

1. **Exact Duplicates**: Row-level comparison using all columns
2. **Case Sensitivity**: String comparisons are case-sensitive by default
3. **Floating Point**: Uses pandas default equality (may have precision issues)

## Known Limitations

### Technical Limitations

| Limitation | Description | Mitigation |
|------------|-------------|------------|
| **Memory Bound** | Dataset must fit in RAM | Use chunked processing for large files |
| **No Streaming** | Entire file loaded at once | Future: implement streaming mode |
| **Single File** | One file per audit request | Batch multiple requests if needed |
| **No Compression** | Cannot read `.gz`, `.zip` directly | Extract before auditing |

### Analytical Limitations

| Limitation | Description | Impact |
|------------|-------------|--------|
| **No Domain Knowledge** | Cannot understand column semantics | May miss domain-specific issues |
| **No Pattern Matching** | Does not detect regex patterns | Email, phone format issues not detected |
| **No Cross-Column Logic** | Columns analyzed independently | Cannot detect logical inconsistencies |
| **No Temporal Awareness** | Does not understand time ordering | Cannot detect temporal anomalies |

### Statistical Limitations

| Limitation | Description | Recommendation |
|------------|-------------|----------------|
| **Distribution Blind** | Does not auto-select outlier method | User should choose based on data characteristics |
| **No Multivariate Outliers** | Only univariate analysis | Use specialized tools for multivariate detection |
| **Sample Size Insensitive** | Same methods for all sizes | Small samples may have unreliable statistics |

## What This Agent Cannot Detect

1. **Semantic Errors**: Incorrect but syntactically valid values (e.g., wrong country code)
2. **Business Rule Violations**: Domain-specific constraints not expressible as types
3. **Referential Integrity**: Cross-table or cross-file relationships
4. **Temporal Ordering Issues**: Out-of-sequence timestamps
5. **Encoding Corruption**: Mojibake or character encoding issues (assumed UTF-8)
6. **Column Misalignment**: Shifted data due to parsing errors before agent receives data

## Reproducibility Guarantees

The agent provides the following reproducibility guarantees:

1. **Deterministic Output**: Same input always produces same output
2. **Version Tracking**: Agent version included in metadata
3. **Config Logging**: All configuration parameters logged
4. **Hash Verification**: Input data hash included for verification
5. **Timestamp Recording**: UTC timestamps for all operations

## Edge Cases

### Handled Edge Cases
- Empty datasets (0 rows) → Returns valid report with zero counts
- Single row datasets → Outlier detection skipped (insufficient data)
- All-null columns → Reported as 100% missing
- Mixed-type columns → Reported with sample values of each type

### Unhandled Edge Cases
- Binary data in string columns → May cause unexpected behavior
- Very wide datasets (>10,000 columns) → Performance degradation expected
- Circular references in JSON input → Will cause recursion error
