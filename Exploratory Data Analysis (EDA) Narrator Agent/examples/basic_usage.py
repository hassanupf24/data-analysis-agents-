"""
EDA Narrator Agent - Basic Usage Example

This example demonstrates the fundamental usage of the EDA Narrator Agent
with a simple synthetic dataset.
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from eda_narrator import EDANarratorAgent, EDARequest, EDAConfig


def create_sample_data() -> pd.DataFrame:
    """Create a synthetic dataset for demonstration."""
    np.random.seed(42)  # For reproducibility
    
    n = 500
    
    data = {
        # Numeric columns with different distributions
        "age": np.random.normal(35, 10, n).clip(18, 80).astype(int),
        "income": np.random.lognormal(10.5, 0.5, n),  # Right-skewed
        "spending_score": np.random.uniform(1, 100, n),
        "credit_score": np.random.normal(700, 50, n).clip(300, 850),
        
        # Correlated columns
        "years_employed": np.random.normal(10, 5, n).clip(0, 40),
        
        # Categorical columns
        "education": np.random.choice(
            ["High School", "Bachelor", "Master", "PhD"],
            n,
            p=[0.3, 0.4, 0.2, 0.1]
        ),
        "region": np.random.choice(
            ["North", "South", "East", "West"],
            n
        ),
        
        # Boolean column
        "is_member": np.random.choice([True, False], n, p=[0.7, 0.3]),
    }
    
    # Add correlation between income and years_employed
    data["income"] = data["income"] + data["years_employed"] * 2000
    
    # Add some missing values
    df = pd.DataFrame(data)
    
    # Introduce missing values
    missing_indices = np.random.choice(n, 25, replace=False)
    df.loc[missing_indices, "income"] = np.nan
    
    missing_indices = np.random.choice(n, 10, replace=False)
    df.loc[missing_indices, "credit_score"] = np.nan
    
    return df


def main():
    """Run basic EDA analysis example."""
    print("=" * 60)
    print("EDA Narrator Agent - Basic Usage Example")
    print("=" * 60)
    print()
    
    # Create sample data
    print("Creating sample dataset...")
    df = create_sample_data()
    print(f"Dataset shape: {df.shape}")
    print()
    
    # Initialize agent
    print("Initializing EDA Narrator Agent...")
    agent = EDANarratorAgent(verbose=False)
    print()
    
    # Create request with default configuration
    request = EDARequest(
        data_frame=df,
        dataset_name="Customer Analysis Dataset",
        config=EDAConfig(
            compute_descriptive=True,
            compute_distribution=True,
            compute_correlation=True,
        )
    )
    
    # Run analysis
    print("Running EDA analysis...")
    result = agent.analyze(request)
    print()
    
    # Display key results
    print("=" * 60)
    print("ANALYSIS RESULTS")
    print("=" * 60)
    print()
    
    # Metadata
    print("📋 METADATA")
    print(f"   Analysis ID: {result.metadata.analysis_id}")
    print(f"   Duration: {result.metadata.duration_seconds:.3f} seconds")
    print(f"   Data Hash: {result.metadata.data_hash[:16]}...")
    print()
    
    # Descriptive Statistics Summary
    if result.descriptive_report:
        print("📊 DESCRIPTIVE STATISTICS")
        print(f"   Total rows: {result.descriptive_report.total_rows}")
        print(f"   Total columns: {result.descriptive_report.total_columns}")
        print(f"   Numeric columns: {result.descriptive_report.numeric_column_count}")
        print(f"   Categorical columns: {result.descriptive_report.categorical_column_count}")
        print()
        
        print("   Numeric Column Summaries:")
        for stats in result.descriptive_report.numeric_stats[:3]:  # First 3
            print(f"   - {stats.column}: mean={stats.mean:.2f}, std={stats.std:.2f}, "
                  f"missing={stats.missing_percentage:.1f}%")
        print()
    
    # Distribution Summary
    if result.distribution_report:
        print("📈 DISTRIBUTION DIAGNOSTICS")
        print(f"   Columns analyzed: {result.distribution_report.columns_analyzed}")
        print(f"   Approximately normal: {result.distribution_report.columns_approximately_normal}")
        print(f"   Skewed columns: {result.distribution_report.columns_skewed}")
        print()
    
    # Correlation Summary
    if result.correlation_report:
        print("🔗 CORRELATION ANALYSIS")
        print(f"   Method: {result.correlation_report.method.value}")
        print(f"   Columns analyzed: {result.correlation_report.columns_analyzed}")
        print(f"   Strong correlations found: {len(result.correlation_report.strong_correlations)}")
        
        if result.correlation_report.strong_correlations:
            print()
            print("   Strong Correlations:")
            for pair in result.correlation_report.strong_correlations:
                print(f"   - {pair.column_1} ↔ {pair.column_2}: r={pair.correlation:.4f}")
        print()
    
    # Analytical Summary
    print("📝 KEY FINDINGS")
    for i, finding in enumerate(result.summary.key_findings, 1):
        print(f"   {i}. {finding}")
    print()
    
    print("⚠️  LIMITATIONS")
    for limitation in result.summary.limitations[:3]:  # First 3
        print(f"   - {limitation.limitation}")
    print()
    
    # Export to JSON
    output_path = Path(__file__).parent / "output" / "basic_example_result.json"
    output_path.parent.mkdir(exist_ok=True)
    output_path.write_text(result.to_json(indent=2))
    print(f"📁 Full results exported to: {output_path}")
    print()
    
    print("=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
