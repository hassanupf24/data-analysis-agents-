# Assumptions and Limitations

This document explicitly states all assumptions made by the EDA Narrator Agent and its known limitations. Understanding these is critical for appropriate use of analysis results.

---

## Assumptions

### 1. Data Integrity Assumptions

| Assumption | Rationale | Impact if Violated |
|------------|-----------|-------------------|
| **Data is correctly formatted** | The agent assumes file parsing produces accurate representation of source data | Parsing errors propagate to all computed statistics |
| **Column types are correctly inferred** | Pandas dtype inference is trusted for type classification | Numeric strings treated as categorical, or vice versa |
| **Missing values are correctly represented** | Standard pandas null types (NaN, None, NaT) are used | Custom missing value codes (e.g., -999, "NA") may be treated as valid data |

### 2. Statistical Assumptions

| Assumption | Rationale | Impact if Violated |
|------------|-----------|-------------------|
| **Observations are independent** | Standard EDA methods assume no autocorrelation or clustering | Time series or clustered data may yield misleading statistics |
| **Numeric columns represent continuous/discrete measurements** | Statistical measures assume valid numeric interpretation | Encoded categorical values yield misleading summary statistics |
| **Sample is representative** | Statistics describe the sample, which should reflect population | Non-representative samples lead to biased conclusions |

### 3. Computational Assumptions

| Assumption | Rationale | Impact if Violated |
|------------|-----------|-------------------|
| **Sufficient sample size for normality tests** | Shapiro-Wilk requires n ≥ 3; larger n provides more power | Small samples may fail to detect non-normality |
| **Correlation computation uses complete cases** | Pairwise complete observations are used | Heavy missing data patterns may bias correlation estimates |
| **Floating-point arithmetic is sufficiently precise** | Standard IEEE 754 double precision is used | Extreme values or very small differences may have precision issues |

---

## Limitations

### 1. Analytical Limitations

| Limitation | Description | Mitigation |
|------------|-------------|------------|
| **EDA is descriptive, not inferential** | Statistics describe the sample, not the population | Use EDA findings to inform hypothesis generation, not to draw final conclusions |
| **No causal inference** | Correlation does not imply causation | Never interpret associations as causal relationships |
| **No visualization** | Agent produces structured data, not charts | Generate visualizations separately using the structured outputs |
| **Numeric correlations only** | Categorical associations not computed | Use chi-squared tests or Cramér's V for categorical associations |
| **Bivariate correlations only** | Multivariate relationships not assessed | Consider PCA, factor analysis, or partial correlations for complex patterns |
| **No time series analysis** | Autocorrelation and trends not examined | Use specialized time series methods for temporal data |

### 2. Technical Limitations

| Limitation | Description | Mitigation |
|------------|-------------|------------|
| **Memory constraints** | Large datasets may exceed available memory | Consider sampling or chunked processing for very large files |
| **Single-machine execution** | No distributed computing support | Use Dask or Spark for truly massive datasets |
| **Normality test sensitivity** | Shapiro-Wilk may reject normality for large samples with minor deviations | Consider effect size alongside p-values |
| **Limited file format support** | CSV, Excel, JSON, Parquet only | Convert other formats before analysis |

### 3. Interpretive Limitations

| Limitation | Description |
|------------|-------------|
| **No domain knowledge** | Agent has no understanding of what variables represent |
| **No context awareness** | Cannot assess whether statistics are surprising given domain |
| **No recommendation generation** | Reports facts but does not suggest next steps |
| **No anomaly explanation** | Detects statistical anomalies but cannot explain their cause |

---

## What This Agent Cannot Determine

1. **Causality**: Whether one variable causes changes in another
2. **Mechanism**: Why two variables are correlated
3. **Sampling bias**: Whether the sample is representative
4. **Measurement error**: Whether observations are accurately recorded
5. **Confounding**: Whether a third variable explains an observed relationship
6. **Generalization**: Whether findings apply beyond this specific dataset
7. **Practical significance**: Whether statistical findings matter in practice

---

## Appropriate Use Cases

✅ **Appropriate**:
- Initial data exploration before modeling
- Data quality screening
- Identifying variables for further investigation
- Documenting dataset characteristics
- Generating hypotheses for formal testing

❌ **Not Appropriate**:
- Drawing causal conclusions
- Making business decisions based solely on EDA
- Replacing domain expert judgment
- Inferring population parameters from sample statistics
- Confirming/rejecting scientific hypotheses

---

## Recommended Follow-Up Actions

After running EDA, consider:

1. **Visual inspection**: Create histograms, scatter plots, box plots
2. **Domain validation**: Have subject matter experts review findings
3. **Formal testing**: Conduct hypothesis tests for key questions
4. **Missing data analysis**: Investigate patterns in missing data
5. **Subgroup analysis**: Examine statistics within meaningful segments
6. **Multivariate analysis**: Explore interactions and confounding

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2024-01-01 | Initial release |

---

*This document should be reviewed and updated as the agent evolves.*
