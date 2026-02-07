"""
EDA Narrator Agent - Notebook-Style Usage Example

This example demonstrates usage patterns suitable for Jupyter notebooks
or interactive Python sessions.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from pprint import pprint

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from eda_narrator import EDANarratorAgent, EDARequest, EDAConfig


# =============================================================================
# CELL 1: Load Data
# =============================================================================

def load_sample_data():
    """Load or create sample data for analysis."""
    np.random.seed(42)
    n = 300
    
    return pd.DataFrame({
        "price": np.random.lognormal(5, 0.5, n),
        "quantity": np.random.poisson(10, n),
        "rating": np.random.uniform(1, 5, n),
        "category": np.random.choice(["Electronics", "Clothing", "Food", "Books"], n),
        "is_sale": np.random.choice([True, False], n, p=[0.2, 0.8]),
    })


# Create dataframe
df = load_sample_data()
print("Data loaded:")
print(df.head())
print(f"\nShape: {df.shape}")


# =============================================================================
# CELL 2: Initialize Agent and Run Analysis
# =============================================================================

# Initialize agent (set verbose=True for debugging)
agent = EDANarratorAgent(verbose=False)

# Create request
request = EDARequest(
    data_frame=df,
    dataset_name="Sales Dataset",
)

# Run analysis
result = agent.analyze(request)
print(f"Analysis completed in {result.metadata.duration_seconds:.3f} seconds")


# =============================================================================
# CELL 3: Quick Summary
# =============================================================================

print("=" * 50)
print("QUICK SUMMARY")
print("=" * 50)

# Key findings
print("\n🔑 Key Findings:")
for finding in result.summary.key_findings:
    print(f"  • {finding}")

# What was analyzed
print(f"\n📊 Analyses performed: {', '.join(result.analyses_performed)}")


# =============================================================================
# CELL 4: Numeric Column Details
# =============================================================================

print("\n" + "=" * 50)
print("NUMERIC COLUMN STATISTICS")
print("=" * 50)

if result.descriptive_report:
    for stats in result.descriptive_report.numeric_stats:
        print(f"\n📈 {stats.column}")
        print(f"   Count: {stats.count} | Missing: {stats.missing_percentage}%")
        print(f"   Mean: {stats.mean:.2f} | Median: {stats.median:.2f}")
        print(f"   Std: {stats.std:.2f} | Range: [{stats.min:.2f}, {stats.max:.2f}]")
        print(f"   Skewness: see distribution report")


# =============================================================================
# CELL 5: Distribution Analysis
# =============================================================================

print("\n" + "=" * 50)
print("DISTRIBUTION ANALYSIS")
print("=" * 50)

if result.distribution_report:
    for diag in result.distribution_report.diagnostics:
        normal_emoji = "✅" if diag.normality_test.is_normal else "❌"
        print(f"\n{normal_emoji} {diag.column}")
        print(f"   Skewness: {diag.skewness:.3f} ({diag.skewness_category.value})")
        print(f"   Kurtosis: {diag.kurtosis:.3f} ({diag.kurtosis_category.value})")
        print(f"   Normality p-value: {diag.normality_test.p_value:.4f}")


# =============================================================================
# CELL 6: Correlation Matrix
# =============================================================================

print("\n" + "=" * 50)
print("CORRELATION MATRIX")
print("=" * 50)

if result.correlation_report and result.correlation_report.columns_analyzed >= 2:
    print(f"\nMethod: {result.correlation_report.method.value}")
    
    # Display as a simple table
    cols = result.correlation_report.column_names
    matrix = result.correlation_report.correlation_matrix
    
    # Header
    header = "          " + "  ".join(f"{c[:8]:>8}" for c in cols)
    print(header)
    
    # Rows
    for row in cols:
        values = [matrix.get(col, {}).get(row, None) for col in cols]
        row_str = f"{row[:8]:>8}  " + "  ".join(
            f"{v:>8.3f}" if v is not None else "     N/A" for v in values
        )
        print(row_str)
    
    # Notable correlations
    if result.correlation_report.strong_correlations:
        print("\n🔗 Strong Correlations:")
        for pair in result.correlation_report.strong_correlations:
            print(f"   {pair.column_1} ↔ {pair.column_2}: r={pair.correlation:.4f}")


# =============================================================================
# CELL 7: Observed Facts
# =============================================================================

print("\n" + "=" * 50)
print("OBSERVED FACTS (Evidence-Based)")
print("=" * 50)

print("\nThese are objective, verifiable statements:\n")
for i, fact in enumerate(result.summary.observed_facts[:8], 1):
    print(f"{i}. {fact.statement}")


# =============================================================================
# CELL 8: Interpretations and Caveats
# =============================================================================

print("\n" + "=" * 50)
print("INTERPRETATIONS (With Caveats)")
print("=" * 50)

if result.summary.interpretations:
    for interp in result.summary.interpretations:
        print(f"\n💭 {interp.statement}")
        print(f"   Confidence: {interp.confidence.value}")
        if interp.caveats:
            print(f"   ⚠️ Caveats:")
            for caveat in interp.caveats:
                print(f"      - {caveat}")
else:
    print("\nNo interpretations generated (data may be straightforward)")


# =============================================================================
# CELL 9: Export Results
# =============================================================================

print("\n" + "=" * 50)
print("EXPORT OPTIONS")
print("=" * 50)

# Export to JSON
json_output = result.to_json(indent=2)
print(f"\nJSON output length: {len(json_output)} characters")

# Export to dict (useful for further processing)
result_dict = result.to_dict()
print(f"Dict keys: {list(result_dict.keys())}")

# Save to file
output_path = Path(__file__).parent / "output" / "notebook_example_result.json"
output_path.parent.mkdir(exist_ok=True)
output_path.write_text(json_output)
print(f"\n📁 Results saved to: {output_path}")


# =============================================================================
# CELL 10: Access Specific Values for Further Analysis
# =============================================================================

print("\n" + "=" * 50)
print("PROGRAMMATIC ACCESS")
print("=" * 50)

# Example: Get mean of first numeric column
if result.descriptive_report and result.descriptive_report.numeric_stats:
    first_col = result.descriptive_report.numeric_stats[0]
    print(f"\nFirst numeric column: {first_col.column}")
    print(f"  Mean: {first_col.mean}")
    print(f"  Std: {first_col.std}")
    
    # Access percentiles
    if first_col.percentiles:
        p50 = first_col.percentiles.get("p50")
        print(f"  Median (p50): {p50}")

# Example: Get strongest correlation
if result.correlation_report and result.correlation_report.strong_correlations:
    strongest = result.correlation_report.strong_correlations[0]
    print(f"\nStrongest correlation:")
    print(f"  Variables: {strongest.column_1}, {strongest.column_2}")
    print(f"  Coefficient: {strongest.correlation}")
    print(f"  Direction: {strongest.direction}")


print("\n" + "=" * 50)
print("Notebook example complete!")
print("=" * 50)
