"""
Basic Usage Example for Visualization Recommendation & Validation Agent

This script demonstrates:
1. Creating column metadata manually
2. Getting visualization recommendations
3. Validating a chart proposal
4. Using DataFrame integration
"""

import pandas as pd
import json
from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import (
    VisualizationRequest,
    ColumnInfo,
    DataType,
    AnalyticalIntent,
    ChartType,
    ValidationRequest,
    ProposedVisualization
)

def print_result(title, result):
    """Helper to print results nicely."""
    print(f"\n{'='*80}")
    print(f" {title}")
    print(f"{'='*80}")
    print(result.to_json(indent=2))

def main():
    # Initialize the agent
    agent = VisualizationAdvisorAgent(verbose=True)
    
    print("VizAdvisor Agent initialized.")

    # -------------------------------------------------------------------------
    # Scenario 1: Manual Recommendation Request
    # -------------------------------------------------------------------------
    print("\n\n--- Scenario 1: Sales Analysis Recommendation ---")
    
    # Define columns metadata manually (simulating data profiling input)
    columns = [
        ColumnInfo(
            name="Product Category",
            data_type=DataType.NOMINAL,
            unique_count=8,
            total_count=1000,
            sample_values=["Electronics", "Furniture", "Clothing", "Books"]
        ),
        ColumnInfo(
            name="Revenue",
            data_type=DataType.CONTINUOUS,
            unique_count=940,
            total_count=1000,
            min_value=1500.0,
            max_value=85000.0
        )
    ]
    
    # Create request
    request = VisualizationRequest(
        columns=columns,
        intent=AnalyticalIntent.COMPARE_VALUES
    )
    
    # Get recommendations
    rec_result = agent.recommend(request)
    
    # Print top recommendation
    top_rec = rec_result.recommendations[0]
    print(f"\nGoal: Compare Revenue by Product Category")
    print(f"Top Recommendation: {top_rec.chart_type.value} (Confidence: {top_rec.confidence})")
    print(f"Rationale: {top_rec.rationale}")
    
    # -------------------------------------------------------------------------
    # Scenario 2: Validation of a Bad Chart Choice
    # -------------------------------------------------------------------------
    print("\n\n--- Scenario 2: Validating a Pie Chart Proposal ---")
    
    # Propose a Pie Chart for the same data
    # (Pie charts are generally poor for >5 categories)
    proposed = ProposedVisualization(
        chart_type=ChartType.PIE,
        x_column="Product Category", # Categories (slices)
        y_column="Revenue"           # Values (angle)
    )
    
    val_request = ValidationRequest(
        proposed=proposed,
        columns=columns,
        intent=AnalyticalIntent.COMPARE_PROPORTIONS
    )
    
    val_result = agent.validate(val_request)
    
    print(f"Proposed: {proposed.chart_type.value}")
    print(f"Is Valid: {val_result.is_valid}")
    print(f"Severity: {val_result.overall_severity.value}")
    
    if val_result.issues:
        print("\nIssues Found:")
        for issue in val_result.issues:
            print(f" - [{issue.severity.value.upper()}] {issue.message}")
            print(f"   Recommendation: {issue.recommendation}")

    # -------------------------------------------------------------------------
    # Scenario 3: DataFrame Integration
    # -------------------------------------------------------------------------
    print("\n\n--- Scenario 3: DataFrame Integration & Trend Analysis ---")
    
    # Create sample DataFrame
    df = pd.DataFrame({
        "Date": pd.date_range(start="2023-01-01", periods=12, freq="M"),
        "Sales": [1200, 1350, 1100, 1600, 1800, 2100, 2200, 1950, 2400, 2800, 3100, 3500],
        "Temperature": [5, 7, 12, 18, 22, 28, 31, 29, 24, 16, 10, 4]
    })
    
    print("DataFrame Created (Monthly Sales & Temp)")
    
    # Recommend chart for showing trend
    trend_result = agent.recommend_from_dataframe(
        df=df,
        columns=["Date", "Sales"],
        intent=AnalyticalIntent.SHOW_TREND
    )
    
    best_trend = trend_result.recommendations[0]
    print(f"\nIntent: {AnalyticalIntent.SHOW_TREND.value}")
    print(f"Recommended: {best_trend.chart_type.value}")
    print(f"Guidance:")
    for tip in best_trend.guidance[:2]:
        print(f" - {tip}")

    # Validate a Scatter Plot for Sales vs Temperature
    print("\nValidating Scatter Plot for Sales vs Temperature (Correlation)...")
    corr_val = agent.validate_chart(
        chart_type=ChartType.SCATTER,
        df=df,
        x_column="Temperature",
        y_column="Sales",
        intent=AnalyticalIntent.SHOW_CORRELATION
    )
    
    print(f"Scatter Plot Valid: {corr_val.is_valid}")
    if not corr_val.is_valid:
        print("Issues:", [i.message for i in corr_val.issues])
    else:
        print("Checklist Passed:")
        for check in corr_val.checklist.data_integrity:
            print(f" [x] {check.item}")

if __name__ == "__main__":
    main()
