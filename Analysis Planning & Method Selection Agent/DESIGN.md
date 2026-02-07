# Analysis Planning and Method Selection Agent - Design Document

## 1. Overview

The Analysis Planning and Method Selection Agent is a specialized module that recommends appropriate analytical methods **before any analysis execution**. It acts as an expert advisor that classifies analytical objectives, evaluates dataset readiness, and provides justified method recommendations with explicit exclusions.

### Core Philosophy
- **Recommend, never execute**: This agent provides guidance only
- **Multiple valid paths**: Always present alternatives when they exist
- **Explicit reasoning**: Every recommendation and exclusion must be justified
- **Conservative assessment**: When uncertain, flag prerequisites rather than assume

## 2. Responsibilities

| Responsibility | Description |
|----------------|-------------|
| Objective Classification | Map user intent to formal analytical categories |
| Dataset Assessment | Evaluate suitability based on size, types, quality indicators |
| Method Recommendation | Suggest valid methods with ranked priorities and justifications |
| Method Exclusion | Explicitly rule out invalid methods with explanations |
| Gap Identification | Identify missing prerequisites and data requirements |

## 3. Analytical Objective Taxonomy

### Primary Categories

1. **DESCRIPTIVE** - Summarize/characterize data
   - Central tendency, dispersion, distribution shape
   - Cross-tabulation, frequency analysis

2. **COMPARATIVE** - Compare groups/conditions
   - Two-group comparisons
   - Multi-group comparisons
   - Paired/matched designs

3. **ASSOCIATIONAL** - Examine relationships
   - Correlation analysis
   - Association tests (categorical)

4. **PREDICTIVE** - Build predictive models
   - Regression (continuous outcome)
   - Classification (categorical outcome)

5. **CAUSAL** - Infer causation
   - Experimental designs
   - Quasi-experimental analyses

6. **EXPLORATORY** - Discover patterns/structures
   - Dimensionality reduction
   - Clustering
   - Anomaly detection

7. **TIME_SERIES** - Analyze temporal patterns
   - Trend analysis
   - Seasonality detection
   - Forecasting

## 4. Method Knowledge Base

### Structured Method Registry
Each method entry contains:
- `method_id`: Unique identifier
- `name`: Human-readable name
- `category`: Primary objective category
- `assumptions`: List of statistical/data assumptions
- `prerequisites`: Required data characteristics
- `sample_size_guidance`: Minimum/recommended sample sizes
- `variable_requirements`: Types and counts needed
- `strengths`: When this method excels
- `limitations`: Known weaknesses
- `alternatives`: Related methods for consideration
- `contraindications`: When this method is inappropriate

### Supported Methods (Phase 1)

**Comparative:**
- Independent T-Test
- Paired T-Test
- Mann-Whitney U Test
- One-Way ANOVA
- Kruskal-Wallis Test
- Chi-Square Test of Independence

**Associational:**
- Pearson Correlation
- Spearman Correlation
- Point-Biserial Correlation

**Predictive:**
- Simple Linear Regression
- Multiple Linear Regression
- Logistic Regression (Binary)
- Decision Tree (Classification/Regression)
- Random Forest (Classification/Regression)

**Exploratory:**
- Principal Component Analysis (PCA)
- K-Means Clustering
- Hierarchical Clustering

## 5. Architecture

### File Structure
```
analysis_planning_agent/
├── __init__.py
├── agent.py              # Main Agent class
├── schemas.py            # Pydantic input/output models
├── objective_classifier.py   # Logic to classify user objectives
├── dataset_assessor.py   # Evaluate dataset readiness
├── method_recommender.py # Core recommendation logic
├── knowledge_base.py     # Method registry and rules
└── utils.py              # Logging and helpers
```

## 6. Input/Output Schemas

### Input Schema: `AnalysisPlanningInput`
```python
{
    "objective_description": str,      # Free-text description of goal
    "objective_type": Optional[Enum],  # If user knows category
    "data": List[Dict],                # Dataset as records
    "target_column": Optional[str],    # If applicable
    "group_columns": Optional[List[str]], # For comparative analyses
    "feature_columns": Optional[List[str]], # Predictors
    "constraints": Optional[Dict]      # User constraints (e.g., must be interpretable)
}
```

### Output Schema: `AnalysisPlanningReport`
```python
{
    "classified_objective": ObjectiveClassification,
    "dataset_assessment": DatasetAssessment,
    "recommended_methods": List[MethodRecommendation],
    "excluded_methods": List[MethodExclusion],
    "preconditions_checklist": List[PreconditionItem],
    "data_gaps": List[DataGap],
    "metadata": ReportMetadata
}
```

## 7. Decision Logic

### Objective Classification Rules
1. Parse objective description for keywords
2. Infer from column specifications (target, groups, features)
3. Cross-validate inferred type with data structure

### Method Selection Pipeline
1. Filter by objective category
2. Filter by variable type compatibility
3. Filter by sample size requirements
4. Check assumption prerequisites
5. Rank by suitability score
6. Identify exclusions with reasons

### Suitability Scoring
- Sample size adequacy (0-25 pts)
- Variable type match (0-25 pts)
- Assumption compatibility (0-25 pts)
- Interpretability (0-15 pts)
- Robustness (0-10 pts)

## 8. Constraints

- ❌ No analysis execution
- ❌ No data modification
- ❌ No oversimplified "just use X" recommendations
- ❌ No hallucinated method capabilities
- ✅ Must explain trade-offs between alternatives
- ✅ Must flag uncertainty explicitly
- ✅ Must provide actionable preconditions

## 9. Example Output Snippet

```json
{
  "recommended_methods": [
    {
      "rank": 1,
      "method_id": "mann_whitney_u",
      "name": "Mann-Whitney U Test",
      "suitability_score": 85,
      "justification": "Non-parametric alternative appropriate because normality assumption not met (Shapiro p=0.02). Sample size (n=45) is adequate.",
      "prerequisites_met": ["two_groups", "ordinal_or_continuous", "adequate_sample"],
      "prerequisites_missing": [],
      "alternative_to": "t_test_independent"
    }
  ],
  "excluded_methods": [
    {
      "method_id": "t_test_independent",
      "name": "Independent T-Test",
      "reason": "Normality assumption violated in Group A (Shapiro p=0.02). Consider Mann-Whitney U as non-parametric alternative."
    }
  ]
}
```

## 10. Limitations

1. Objective classification from free text is heuristic and may require user confirmation
2. Sample size thresholds are guidelines, not absolute rules
3. Some complex designs (e.g., mixed-effects models) are not covered in Phase 1
4. Cannot assess data quality issues (relies on separate Data Quality Agent)
5. Causal inference recommendations are conservative and may over-require experimental design
