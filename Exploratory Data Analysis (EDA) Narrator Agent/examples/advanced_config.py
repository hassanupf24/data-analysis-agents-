"""
EDA Narrator Agent - Advanced Configuration Example

This example demonstrates advanced configuration options including:
- Custom correlation methods
- Different normality tests
- Column filtering
- Custom thresholds
"""

import pandas as pd
import numpy as np
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from eda_narrator import (
    EDANarratorAgent,
    EDARequest,
    EDAConfig,
    CorrelationMethod,
    NormalityTest,
)


def create_complex_dataset() -> pd.DataFrame:
    """Create a more complex dataset with various characteristics."""
    np.random.seed(123)
    n = 1000
    
    # Create base features
    x1 = np.random.exponential(5, n)  # Heavily right-skewed
    x2 = np.random.normal(0, 1, n)    # Normal
    x3 = np.random.uniform(-10, 10, n)  # Uniform
    
    # Create correlated features
    y1 = x1 * 2 + np.random.normal(0, 2, n)  # Strong positive correlation with x1
    y2 = -x2 * 1.5 + np.random.normal(0, 1, n)  # Strong negative correlation with x2
    
    # Create weakly correlated features
    z1 = x3 * 0.3 + np.random.normal(0, 5, n)  # Weak correlation
    
    # Create categorical with varying entropy
    cat_low_entropy = np.random.choice(["A", "B"], n, p=[0.95, 0.05])  # Low diversity
    cat_high_entropy = np.random.choice(["A", "B", "C", "D", "E"], n)  # High diversity
    
    # Create column with outliers
    with_outliers = np.random.normal(100, 10, n)
    outlier_indices = np.random.choice(n, 20, replace=False)
    with_outliers[outlier_indices] = np.random.choice([0, 500], 20)
    
    df = pd.DataFrame({
        "exponential_dist": x1,
        "normal_dist": x2,
        "uniform_dist": x3,
        "corr_positive": y1,
        "corr_negative": y2,
        "corr_weak": z1,
        "with_outliers": with_outliers,
        "category_low_entropy": cat_low_entropy,
        "category_high_entropy": cat_high_entropy,
        "id_column": range(n),  # Should be excluded
    })
    
    # Add missing values with pattern
    missing_mask = np.random.random(n) < 0.05
    df.loc[missing_mask, "exponential_dist"] = np.nan
    
    return df


def example_spearman_correlation():
    """Example using Spearman correlation for non-linear relationships."""
    print("\n" + "=" * 60)
    print("Example 1: Spearman Correlation (Non-parametric)")
    print("=" * 60)
    
    df = create_complex_dataset()
    agent = EDANarratorAgent(verbose=False)
    
    request = EDARequest(
        data_frame=df,
        dataset_name="Complex Dataset - Spearman",
        config=EDAConfig(
            correlation_method=CorrelationMethod.SPEARMAN,
            correlation_threshold_strong=0.6,  # Lower threshold
            correlation_threshold_moderate=0.3,
            exclude_columns=["id_column"],  # Exclude ID column
        )
    )
    
    result = agent.analyze(request)
    
    print(f"\nMethod: {result.correlation_report.method.value}")
    print(f"Strong correlations: {len(result.correlation_report.strong_correlations)}")
    
    for pair in result.correlation_report.strong_correlations:
        print(f"  - {pair.column_1} ↔ {pair.column_2}: ρ={pair.correlation:.4f}")


def example_dagostino_normality():
    """Example using D'Agostino-Pearson normality test."""
    print("\n" + "=" * 60)
    print("Example 2: D'Agostino-Pearson Normality Test")
    print("=" * 60)
    
    df = create_complex_dataset()
    agent = EDANarratorAgent(verbose=False)
    
    request = EDARequest(
        data_frame=df,
        dataset_name="Complex Dataset - D'Agostino",
        config=EDAConfig(
            normality_test=NormalityTest.DAGOSTINO,
            normality_alpha=0.01,  # Stricter significance level
            compute_correlation=False,  # Skip correlation for this example
            exclude_columns=["id_column"],
        )
    )
    
    result = agent.analyze(request)
    
    print(f"\nNormality test: {result.distribution_report.normality_test_used.value}")
    print(f"Alpha level: {result.distribution_report.alpha_level}")
    print(f"Columns analyzed: {result.distribution_report.columns_analyzed}")
    print(f"Approximately normal: {result.distribution_report.columns_approximately_normal}")
    
    print("\nDistribution details:")
    for diag in result.distribution_report.diagnostics[:5]:
        normal_str = "✓ Normal" if diag.normality_test.is_normal else "✗ Non-normal"
        print(f"  - {diag.column}: skew={diag.skewness:.3f}, kurt={diag.kurtosis:.3f} [{normal_str}]")


def example_selective_analysis():
    """Example analyzing only specific columns."""
    print("\n" + "=" * 60)
    print("Example 3: Selective Column Analysis")
    print("=" * 60)
    
    df = create_complex_dataset()
    agent = EDANarratorAgent(verbose=False)
    
    # Analyze only specific columns of interest
    request = EDARequest(
        data_frame=df,
        dataset_name="Complex Dataset - Selected Columns",
        config=EDAConfig(
            include_columns=["normal_dist", "corr_positive", "corr_negative", "with_outliers"],
            compute_descriptive=True,
            compute_distribution=True,
            compute_correlation=True,
        )
    )
    
    result = agent.analyze(request)
    
    print(f"\nColumns analyzed for correlation: {result.correlation_report.columns_analyzed}")
    print(f"Column names: {result.correlation_report.column_names}")
    
    print("\nNumeric column statistics:")
    for stats in result.descriptive_report.numeric_stats:
        print(f"  - {stats.column}: mean={stats.mean:.2f}, CV={stats.coefficient_of_variation}%")


def example_custom_percentiles():
    """Example with custom percentile configuration."""
    print("\n" + "=" * 60)
    print("Example 4: Custom Percentiles")
    print("=" * 60)
    
    df = create_complex_dataset()
    agent = EDANarratorAgent(verbose=False)
    
    request = EDARequest(
        data_frame=df,
        dataset_name="Complex Dataset - Custom Percentiles",
        config=EDAConfig(
            percentiles=[0.05, 0.25, 0.5, 0.75, 0.95],  # Custom percentiles
            compute_distribution=False,
            compute_correlation=False,
            exclude_columns=["id_column", "category_low_entropy", "category_high_entropy"],
        )
    )
    
    result = agent.analyze(request)
    
    print("\nCustom percentiles for numeric columns:")
    for stats in result.descriptive_report.numeric_stats[:3]:
        print(f"\n  {stats.column}:")
        for pct, val in stats.percentiles.items():
            print(f"    {pct}: {val:.2f}")


def example_facts_vs_interpretations():
    """Example highlighting the separation of facts and interpretations."""
    print("\n" + "=" * 60)
    print("Example 5: Facts vs Interpretations")
    print("=" * 60)
    
    df = create_complex_dataset()
    agent = EDANarratorAgent(verbose=False)
    
    request = EDARequest(
        data_frame=df,
        dataset_name="Complex Dataset - Facts Analysis",
        config=EDAConfig(
            correlation_threshold_strong=0.5,
            exclude_columns=["id_column"],
        )
    )
    
    result = agent.analyze(request)
    
    print("\n📊 OBSERVED FACTS (Objective, verifiable):")
    print("-" * 50)
    for i, fact in enumerate(result.summary.observed_facts[:5], 1):
        print(f"{i}. {fact.statement}")
        print(f"   Reference: {fact.statistic_reference} = {fact.statistic_value}")
        print()
    
    print("\n💡 INTERPRETATIONS (Derived from facts):")
    print("-" * 50)
    for i, interp in enumerate(result.summary.interpretations, 1):
        print(f"{i}. {interp.statement}")
        print(f"   Confidence: {interp.confidence.value}")
        print(f"   Caveats: {', '.join(interp.caveats[:2])}")
        print()
    
    print("\n⚠️  KEY PRINCIPLE:")
    print("   Every interpretation above is supported by observed facts.")
    print("   No causal claims are made - only statistical associations.")


def main():
    """Run all advanced examples."""
    print("=" * 60)
    print("EDA Narrator Agent - Advanced Configuration Examples")
    print("=" * 60)
    
    example_spearman_correlation()
    example_dagostino_normality()
    example_selective_analysis()
    example_custom_percentiles()
    example_facts_vs_interpretations()
    
    print("\n" + "=" * 60)
    print("All advanced examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
