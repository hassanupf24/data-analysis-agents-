"""
Example Usage of the Data Quality Auditor Agent

This module demonstrates various ways to use the agent for
comprehensive data quality auditing.
"""

import json
from pathlib import Path

# Ensure we can import from the parent package
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_quality_auditor import (
    DataQualityAuditorAgent,
    AuditRequest,
    AuditConfig,
)
from data_quality_auditor.schemas import OutlierMethod


def example_basic_audit():
    """
    Basic example: Audit a CSV file with default settings.
    
    This is the simplest way to use the agent.
    """
    print("=" * 60)
    print("EXAMPLE 1: Basic Audit")
    print("=" * 60)
    
    # Initialize the agent
    agent = DataQualityAuditorAgent()
    
    # Create a request with the sample data
    sample_file = Path(__file__).parent / "sample_data.csv"
    
    request = AuditRequest(
        file_path=str(sample_file),
        config=AuditConfig()  # Use all defaults
    )
    
    # Run the audit
    result = agent.audit(request)
    
    # Print summary
    print(f"\nAudit ID: {result.metadata.audit_id}")
    print(f"Duration: {result.metadata.duration_seconds:.3f} seconds")
    print(f"Quality Score: {result.summary.overall_quality_score}/100")
    print(f"Total Issues: {result.summary.total_issues}")
    
    # Print issues
    if result.summary.issues:
        print("\nIssues Found:")
        for issue in result.summary.issues:
            print(f"  [{issue.severity.value.upper()}] {issue.message}")
            if issue.column:
                print(f"    Column: {issue.column}")
    
    return result


def example_custom_config():
    """
    Example: Audit with custom configuration.
    
    Shows how to customize the audit behavior.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Custom Configuration")
    print("=" * 60)
    
    agent = DataQualityAuditorAgent(verbose=True)
    
    sample_file = Path(__file__).parent / "sample_data.csv"
    
    # Custom configuration
    config = AuditConfig(
        check_schema=True,
        check_missing=True,
        check_duplicates=True,
        check_type_consistency=True,
        check_outliers=True,
        # Use MAD method for outliers (more robust)
        outlier_method=OutlierMethod.MAD,
        outlier_threshold_mad=3.0,
        # Treat empty strings as missing
        treat_empty_string_as_missing=True,
        treat_whitespace_as_missing=True,
    )
    
    request = AuditRequest(
        file_path=str(sample_file),
        config=config,
        request_id="example-002"  # Optional tracking ID
    )
    
    result = agent.audit(request)
    
    # Print outlier details
    if result.outlier_report:
        print(f"\nOutlier Detection (MAD method):")
        for col in result.outlier_report.column_details:
            if col.outlier_count > 0:
                print(f"  {col.column}: {col.outlier_count} outliers")
                print(f"    Bounds: [{col.lower_bound:.2f}, {col.upper_bound:.2f}]")
    
    return result


def example_schema_only():
    """
    Example: Quick schema inspection.
    
    Sometimes you only need to understand the structure of the data.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Schema Inspection Only")
    print("=" * 60)
    
    agent = DataQualityAuditorAgent()
    
    sample_file = Path(__file__).parent / "sample_data.csv"
    
    # Schema-only configuration
    config = AuditConfig(
        check_schema=True,
        check_missing=False,
        check_duplicates=False,
        check_type_consistency=False,
        check_outliers=False,
    )
    
    request = AuditRequest(
        file_path=str(sample_file),
        config=config,
    )
    
    result = agent.audit(request)
    
    # Print schema details
    if result.schema_report:
        schema = result.schema_report
        print(f"\nDataset Shape: {schema.row_count} rows × {schema.column_count} columns")
        print(f"Memory Usage: {schema.memory_usage_bytes / 1024:.2f} KB")
        print("\nColumns:")
        for col in schema.columns:
            print(f"  {col.position}. {col.name}")
            print(f"     Type: {col.pandas_dtype} ({col.inferred_category.value})")
            print(f"     Unique: {col.unique_count}, Nullable: {col.nullable}")
            if col.sample_values:
                print(f"     Samples: {col.sample_values[:3]}")
    
    return result


def example_dataframe_input():
    """
    Example: Audit a pandas DataFrame directly.
    
    You can pass a DataFrame instead of a file path.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 4: DataFrame Input")
    print("=" * 60)
    
    import pandas as pd
    import numpy as np
    
    # Create a sample DataFrame with various issues
    np.random.seed(42)  # For reproducibility
    
    df = pd.DataFrame({
        "id": range(1, 101),
        "name": ["Alice", "Bob", "Charlie", None, "Eve"] * 20,
        "age": [25, 30, 35, 28, 150] * 20,  # 150 is an outlier
        "salary": np.random.normal(50000, 10000, 100),
        "department": ["Engineering", "Sales", "Sales", "HR", "Engineering"] * 20,
        "mixed_column": [1, "two", 3, "four", 5] * 20,  # Mixed types
    })
    
    # Add some duplicates
    df = pd.concat([df, df.iloc[:5]], ignore_index=True)
    
    # Add some outliers to salary
    df.loc[0, "salary"] = 200000
    df.loc[1, "salary"] = 5000
    
    agent = DataQualityAuditorAgent()
    
    request = AuditRequest(
        data_frame=df,
        config=AuditConfig(),
    )
    
    result = agent.audit(request)
    
    print(f"\nQuality Score: {result.summary.overall_quality_score}/100")
    print(f"Issues Found: {result.summary.total_issues}")
    
    # Detailed issue breakdown
    if result.missing_report:
        print(f"\nMissing Values:")
        print(f"  Overall: {result.missing_report.overall_missing_percentage}%")
        for col in result.missing_report.column_details:
            print(f"  {col.column}: {col.missing_count} ({col.missing_percentage}%)")
    
    if result.duplicate_report:
        print(f"\nDuplicates:")
        print(f"  {result.duplicate_report.duplicate_row_count} duplicate rows ({result.duplicate_report.duplicate_percentage}%)")
    
    if result.type_consistency_report:
        print(f"\nType Inconsistencies:")
        for inc in result.type_consistency_report.inconsistencies:
            print(f"  {inc.column}: {list(inc.detected_types.keys())}")
    
    return result


def example_json_output():
    """
    Example: Export audit results to JSON.
    
    Shows how to get structured JSON output for downstream processing.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 5: JSON Output for Downstream Agents")
    print("=" * 60)
    
    agent = DataQualityAuditorAgent()
    
    sample_file = Path(__file__).parent / "sample_data.csv"
    
    request = AuditRequest(
        file_path=str(sample_file),
        config=AuditConfig(),
    )
    
    result = agent.audit(request)
    
    # Get JSON output
    json_output = result.to_json(indent=2)
    
    # Save to file
    output_path = Path(__file__).parent / "sample_report.json"
    output_path.write_text(json_output, encoding="utf-8")
    
    print(f"\nFull report saved to: {output_path}")
    
    # Also get as dictionary for programmatic access
    result_dict = result.to_dict()
    
    print(f"\nResult structure:")
    for key in result_dict.keys():
        print(f"  - {key}")
    
    # Example: Extract specific data for downstream agent
    downstream_data = {
        "audit_id": result.metadata.audit_id,
        "data_hash": result.metadata.data_hash,
        "quality_score": result.summary.overall_quality_score,
        "issues": [
            {
                "category": issue.category,
                "severity": issue.severity.value,
                "column": issue.column,
                "message": issue.message,
            }
            for issue in result.summary.issues
        ]
    }
    
    print(f"\nDownstream payload (for next agent):")
    print(json.dumps(downstream_data, indent=2))
    
    return result


def main():
    """Run all examples."""
    print("\n" + "#" * 60)
    print("# DATA QUALITY AUDITOR AGENT - EXAMPLE USAGE")
    print("#" * 60 + "\n")
    
    # Check if sample data exists
    sample_file = Path(__file__).parent / "sample_data.csv"
    if not sample_file.exists():
        print("Creating sample data file...")
        _create_sample_data(sample_file)
    
    # Run examples
    example_basic_audit()
    example_custom_config()
    example_schema_only()
    example_dataframe_input()
    example_json_output()
    
    print("\n" + "#" * 60)
    print("# ALL EXAMPLES COMPLETED")
    print("#" * 60 + "\n")


def _create_sample_data(path: Path):
    """Create sample data file for examples."""
    import pandas as pd
    import numpy as np
    
    np.random.seed(42)
    n = 100
    
    df = pd.DataFrame({
        "customer_id": range(1, n + 1),
        "name": [f"Customer_{i}" for i in range(1, n + 1)],
        "email": [f"customer{i}@example.com" if i % 10 != 0 else None for i in range(1, n + 1)],
        "age": np.random.randint(18, 80, n),
        "income": np.random.normal(50000, 15000, n),
        "category": np.random.choice(["A", "B", "C"], n),
        "score": [np.random.uniform(0, 100) if i % 20 != 0 else "" for i in range(1, n + 1)],
        "signup_date": pd.date_range("2020-01-01", periods=n, freq="D"),
    })
    
    # Add some issues
    df.loc[0, "age"] = 150  # Outlier
    df.loc[5, "income"] = 500000  # Outlier
    df.loc[10, "income"] = -5000  # Outlier
    df = pd.concat([df, df.iloc[:3]], ignore_index=True)  # Duplicates
    
    df.to_csv(path, index=False)
    print(f"Sample data created at: {path}")


if __name__ == "__main__":
    main()
