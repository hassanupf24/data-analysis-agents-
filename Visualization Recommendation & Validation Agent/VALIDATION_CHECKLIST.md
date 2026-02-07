# Visualization Validation Checklist

This document provides a comprehensive pre-publication checklist for validating data visualizations.

## Quick Reference Checklist

Use this checklist before publishing any data visualization.

### ✅ Data Integrity Checks

- [ ] **Data types match chart requirements**
  - Numeric columns for quantitative axes
  - Ordered columns (temporal/ordinal) for line chart X-axis
  - Categorical columns for grouping/coloring

- [ ] **Negative values handled appropriately**
  - Pie charts cannot show negative values
  - Size encoding cannot show negative values
  - Diverging color scales for positive/negative

- [ ] **Category count is manageable**
  - Pie charts: ≤7 slices
  - Bar charts: ≤20-30 categories
  - Color legends: ≤10 distinct colors

- [ ] **Missing values are addressed**
  - Gaps in line charts are intentional or interpolated
  - Missing categories are explained or excluded

### ✅ Axis Integrity Checks

- [ ] **Y-axis starts at zero (where required)**
  - Bar charts: MUST start at zero
  - Area charts: MUST start at zero
  - Line charts: Zero baseline preferred unless change focus

- [ ] **Axis scales are appropriate**
  - Linear scale is default
  - Log scale clearly labeled if used
  - No zero or negative values with log scale

- [ ] **Dual axes avoided or justified**
  - Single Y-axis preferred
  - If dual axes required: clearly labeled with consistent zero

- [ ] **Aspect ratio appropriate**
  - Line charts: avoid extreme ratios (0.2 - 5.0)
  - Consistent ratio across comparable charts

### ✅ Encoding Validity Checks

- [ ] **Color encoding is appropriate**
  - ≤10 categorical colors
  - Sequential palette for quantitative values
  - Diverging palette for positive/negative

- [ ] **Size encoding used correctly**
  - Numeric data only
  - Non-negative values only
  - Legend provided for scale

- [ ] **Position encoding maximized**
  - Most important data on position (X/Y)
  - Secondary data on color/size

### ✅ Accessibility Checks

- [ ] **Colorblind-safe palette**
  - Test with colorblindness simulator
  - Avoid red-green only distinctions
  - Use patterns or labels as backup

- [ ] **Screen reader friendly**
  - Alt text describes key insight
  - Data table available as fallback
  - ARIA labels on interactive elements

- [ ] **Sufficient contrast**
  - Text readable on background
  - Data marks distinguishable

### ✅ Interpretability Checks

- [ ] **Chart type matches intent**
  - Trends → Line chart
  - Comparison → Bar chart
  - Correlation → Scatter plot
  - Distribution → Histogram/Box plot
  - Proportions → Stacked bar (not pie)

- [ ] **Title states the insight**
  - Not just "Sales by Region"
  - Better: "Eastern Region Leads Q4 Sales Growth"

- [ ] **Axes are clearly labeled**
  - Include units (USD, %, count)
  - Use readable formatting (1M not 1000000)

- [ ] **Legend is unambiguous**
  - Categories clearly named
  - Order matches data or is alphabetical

- [ ] **Source and date indicated**
  - Data source credited
  - Date range specified

---

## Detailed Validation Guide

### 1. Bar Chart Validation

#### Critical Checks
- ✅ Y-axis starts at zero
- ✅ Bars have equal width
- ✅ Consistent spacing between bars
- ✅ Sorted by value unless order is inherent

#### Common Mistakes
- ❌ Truncated Y-axis exaggerates differences
- ❌ 3D bars distort comparison
- ❌ Too many categories (>20) causes clutter
- ❌ Using bar chart for continuous X-axis

#### Recommended Practices
- Sort bars descending for ranking
- Use horizontal bars for long labels
- Highlight specific bars with color

### 2. Line Chart Validation

#### Critical Checks
- ✅ X-axis is temporal or ordinal (ordered)
- ✅ Time intervals are consistent or explained
- ✅ Multiple lines are distinguishable (≤5-7)

#### Common Mistakes
- ❌ Using for unordered categories
- ❌ Cherry-picking time range
- ❌ Not indicating missing data points
- ❌ Extreme aspect ratios distorting trend

#### Recommended Practices
- Bank to ~45° for trend perception
- Use markers for discrete points
- Add reference lines if needed

### 3. Scatter Plot Validation

#### Critical Checks
- ✅ Both axes are numeric
- ✅ Points are visible (not over-plotted)
- ✅ Zero relationship isn't implied as correlation

#### Common Mistakes
- ❌ Too many points without transparency
- ❌ Fitted line when relationship is unclear
- ❌ Implying causation from correlation

#### Recommended Practices
- Use transparency for many points
- Consider hexbin for very dense data
- Show R² or correlation coefficient

### 4. Pie Chart Validation

#### Critical Checks
- ✅ ≤7 slices (ideally 3-5)
- ✅ No negative values
- ✅ Percentages sum to 100%
- ✅ Values labeled on chart

#### Common Mistakes
- ❌ Too many slices
- ❌ 3D pie charts
- ❌ Exploded slices distorting area
- ❌ Starting at angle other than 12 o'clock

#### Recommended Alternative
Consider using a horizontal bar chart instead, which provides:
- More accurate value comparison
- Better label readability
- Easier sorting

### 5. Histogram/Distribution Validation

#### Critical Checks
- ✅ Bin width is appropriate
- ✅ Bins do not overlap
- ✅ Y-axis label indicates count or density

#### Common Mistakes
- ❌ Too few bins hides distribution shape
- ❌ Too many bins shows noise
- ❌ Inconsistent bin widths
- ❌ Confusing with bar chart

#### Recommended Practices
- Start with Sturges' rule or Freedman-Diaconis
- Show density for comparing different sample sizes
- Add rug plot for small samples

### 6. Heatmap Validation

#### Critical Checks
- ✅ Color scale is sequential or diverging
- ✅ Missing values are indicated
- ✅ Cell values labeled if space permits

#### Common Mistakes
- ❌ Rainbow color scale (perceptually uneven)
- ❌ Too many categories per axis
- ❌ No indication of scale

#### Recommended Practices
- Use sequential for positive values
- Use diverging for values around zero
- Ensure colorblind safety

---

## Severity Quick Reference

| Severity | Meaning | Action |
|----------|---------|--------|
| **ERROR** | Chart is fundamentally misleading | Do not publish |
| **WARNING** | Chart may mislead or has usability issues | Review and justify |
| **INFO** | Suggestion for improvement | Consider implementing |
| **PASS** | Check passed | No action needed |

---

## Automated Validation with Agent

```python
from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import ChartType, AnalyticalIntent

agent = VisualizationAdvisorAgent()

# Validate before publishing
result = agent.validate_chart(
    chart_type=ChartType.BAR_VERTICAL,
    df=my_data,
    x_column="category",
    y_column="value",
    intent=AnalyticalIntent.COMPARE_VALUES,
    starts_at_zero=True  # Confirm zero baseline
)

# Check results
if not result.is_valid:
    print("DO NOT PUBLISH - Chart has errors:")
    for issue in result.issues:
        if issue.severity.value == "error":
            print(f"  ❌ {issue.message}")

# Review checklist
for item in result.checklist.all_items:
    status = "✅" if item.status.value == "pass" else "⚠️"
    print(f"{status} {item.item}")
```
