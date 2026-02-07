# Visualization Recommendation Tables

This document provides the complete mapping tables used by the Visualization Recommendation & Validation Agent.

## Data Type to Encoding Channel Mapping

Based on Munzner's visualization analysis framework and Cleveland & McGill's perceptual ranking.

### Encoding Channels (Ranked by Perceptual Accuracy)

| Rank | Channel | Best For | Accuracy |
|------|---------|----------|----------|
| 1 | Position (common scale) | Quantitative comparison | Highest |
| 2 | Length | Quantitative magnitude | High |
| 3 | Angle | Part-to-whole (with caveats) | Medium |
| 4 | Area | Magnitude (size encoding) | Low |
| 5 | Color Saturation/Luminance | Ordinal ranking | Low |
| 6 | Color Hue | Categorical distinction | N/A (nominal) |
| 7 | Shape | Categorical distinction | N/A (nominal) |

### Valid Encodings by Data Type

| Data Type | Valid Encodings |
|-----------|-----------------|
| **CONTINUOUS** | Position X, Position Y, Length, Color Saturation, Color Luminance, Size |
| **DISCRETE** | Position X, Position Y, Length, Size |
| **NOMINAL** | Position X, Position Y, Color Hue, Shape |
| **ORDINAL** | Position X, Position Y, Color Saturation, Color Luminance, Size |
| **BINARY** | Position X, Position Y, Color Hue, Shape |
| **TEMPORAL** | Position X (always) |
| **GEOGRAPHIC** | Position X, Position Y (map coordinates) |

## Intent to Chart Type Mapping

Charts are ranked by priority (10 = highest recommendation).

### COMPARE_VALUES
*Compare magnitudes across categories*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Bar (Horizontal) | 10 | 1 categorical + 1 numeric |
| Bar (Vertical) | 9 | 1 categorical + 1 numeric |
| Lollipop | 8 | 1 categorical + 1 numeric |
| Dot Plot | 7 | 1 categorical + 1 numeric |

### COMPARE_DISTRIBUTIONS
*Compare data spread across groups*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Box Plot | 10 | 1 numeric + optional categorical |
| Violin | 9 | 1 numeric + optional categorical |
| Histogram | 8 | 1 numeric |
| Density | 7 | 1 numeric |
| Strip | 6 | 1 numeric + optional categorical |

### COMPARE_PROPORTIONS
*Compare parts of a whole*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Bar (100%) | 10 | 2 categorical + 1 numeric |
| Waffle | 8 | 1 categorical + 1 numeric |
| Treemap | 6 | 1+ categorical + 1 numeric |
| Pie* | 4 | 1 categorical + 1 numeric (≤5 categories) |

*\*Pie charts have low priority due to angle perception limitations*

### SHOW_TREND
*Show change over time*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Line | 10 | 1 temporal + 1 numeric |
| Area | 7 | 1 temporal + 1 numeric |
| Bar (Vertical) | 5 | 1 temporal + 1 numeric |

### SHOW_CHANGE
*Show before/after or delta*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Slope | 10 | 2+ numeric (time points) |
| Bar (Grouped) | 8 | 2 categorical + 1 numeric |
| Line | 7 | 1 temporal/ordinal + 1 numeric |

### SHOW_CORRELATION
*Show relationship between variables*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Scatter | 10 | 2 numeric |
| Heatmap | 7 | 2 categorical + 1 numeric (correlation matrix) |
| Scatter Matrix | 6 | 3+ numeric |

### SHOW_DISTRIBUTION
*Show data spread/shape*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Histogram | 10 | 1 numeric |
| Box Plot | 9 | 1 numeric |
| Violin | 8 | 1 numeric |
| Density | 7 | 1 numeric |

### SHOW_COMPOSITION
*Show parts of a whole*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Bar (Stacked) | 10 | 2 categorical + 1 numeric |
| Area (Stacked) | 8 | 1 temporal + 1 categorical + 1 numeric |
| Treemap | 7 | 1+ categorical + 1 numeric |
| Waffle | 6 | 1 categorical + 1 numeric |
| Pie* | 4 | 1 categorical + 1 numeric |

### SHOW_RANKING
*Display ordered values*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Bar (Horizontal) | 10 | 1 categorical + 1 numeric |
| Lollipop | 9 | 1 categorical + 1 numeric |
| Dot Plot | 8 | 1 categorical + 1 numeric |

### SHOW_HIERARCHY
*Show parent-child relationships*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Treemap | 10 | 2+ categorical (hierarchical) + 1 numeric |
| Sunburst | 8 | 2+ categorical (hierarchical) + 1 numeric |

### SHOW_FLOW
*Show movement between states*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Parallel Coordinates | 8 | 3+ numeric/ordinal |

### SHOW_GEOGRAPHIC
*Show location-based data*

| Chart Type | Priority | Requirements |
|------------|----------|--------------|
| Choropleth | 10 | 1 geographic + 1 numeric |
| Point Map | 9 | 2 geographic (lat/lon) + optional numeric |

## Chart Type Requirements

### Column Count Requirements

| Chart Type | Min Columns | Max Columns |
|------------|-------------|-------------|
| Histogram | 1 | 2 |
| Box Plot | 1 | 3 |
| Bar (Vertical/Horizontal) | 2 | 4 |
| Line | 2 | 6 |
| Scatter | 2 | 5 |
| Heatmap | 3 | 3 |
| Bar (Stacked/Grouped) | 3 | 4 |
| Pie | 2 | 2 |

### Category Limits

| Chart Type | Max Categories | Reason |
|------------|----------------|--------|
| Pie/Donut | 5-7 | Angle perception limits |
| Bar (Vertical) | 20 | X-axis label spacing |
| Bar (Horizontal) | 30 | More space for labels |
| Line (series) | 5-7 | Line distinguishability |
| Heatmap | 50×50 | Cell visibility |
| Color Legend | 10 | Color distinguishability |

## Anti-Pattern Reference

Charts to avoid in specific contexts:

| Context | Avoid | Reason |
|---------|-------|--------|
| Non-temporal X-axis | Line chart | Implies continuity where none exists |
| Precise comparison needed | Pie chart | Angle perception less accurate than length |
| Many categories (>7) | Pie chart | Too many slices to compare |
| Negative values | Pie chart | Cannot represent < 0 |
| Need accurate comparison | Radar chart | Area distortion, axis order effects |
| Large dataset | Scatter (unsampled) | Overplotting obscures patterns |
| Multi-series comparison | Stacked bar | Only bottom has common baseline |

## Validation Rules Summary

### ERROR-Level Rules (Chart Invalid)

| Rule | Applies To | Check |
|------|------------|-------|
| Zero Baseline | Bar, Area | Y-axis must start at 0 |
| Numeric Required | Scatter | X and Y must be numeric |
| Ordered X Required | Line | X must be temporal/ordinal |
| No Negative Values | Pie, Size encoding | All values must be ≥ 0 |
| No Zero Values | Log scale | Cannot compute log(0) |

### WARNING-Level Rules (Review Required)

| Rule | Applies To | Check |
|------|------------|-------|
| High Cardinality | Bar, Color | >20 categories may clutter |
| Many Slices | Pie | >7 slices reduce accuracy |
| Dual Axis | Any | Subjective interpretation risk |
| Intent Mismatch | Any | Chart type doesn't match purpose |

### INFO-Level Rules (Suggestions)

| Rule | Applies To | Suggestion |
|------|------------|------------|
| Size Accuracy | Size encoding | Add labels for precision |
| Color Accessibility | Color encoding | Consider colorblind users |
| Log Scale Labeling | Log scale | Clearly indicate non-linear |
