"""
Example usage of the Analysis Planning and Method Selection Agent.

This script demonstrates all key features of the agent.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import json
from analysis_planning_agent import (
    AnalysisPlanningAgent,
    analyze_and_plan,
    ObjectiveCategory
)


def example_comparative_analysis():
    """Example: Two-group comparison (t-test context)."""
    print("=" * 60)
    print("EXAMPLE 1: Two-Group Comparison")
    print("=" * 60)
    
    # Sample data: Comparing test scores between two teaching methods
    data = [
        {"method": "Traditional", "score": 75, "study_hours": 10},
        {"method": "Traditional", "score": 82, "study_hours": 12},
        {"method": "Traditional", "score": 69, "study_hours": 8},
        {"method": "Traditional", "score": 78, "study_hours": 11},
        {"method": "Traditional", "score": 85, "study_hours": 14},
        {"method": "Traditional", "score": 73, "study_hours": 9},
        {"method": "Traditional", "score": 80, "study_hours": 13},
        {"method": "Traditional", "score": 77, "study_hours": 10},
        {"method": "Traditional", "score": 71, "study_hours": 8},
        {"method": "Traditional", "score": 84, "study_hours": 15},
        {"method": "Interactive", "score": 88, "study_hours": 11},
        {"method": "Interactive", "score": 92, "study_hours": 13},
        {"method": "Interactive", "score": 85, "study_hours": 10},
        {"method": "Interactive", "score": 90, "study_hours": 12},
        {"method": "Interactive", "score": 94, "study_hours": 14},
        {"method": "Interactive", "score": 86, "study_hours": 10},
        {"method": "Interactive", "score": 89, "study_hours": 12},
        {"method": "Interactive", "score": 91, "study_hours": 13},
        {"method": "Interactive", "score": 87, "study_hours": 11},
        {"method": "Interactive", "score": 93, "study_hours": 15},
    ] * 2  # 40 records total
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_description": "Compare test scores between traditional and interactive teaching methods",
        "data": data,
        "target_column": "score",
        "group_columns": ["method"]
    })
    
    print_summary(result)
    return result


def example_regression_analysis():
    """Example: Predictive modeling (regression context)."""
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Predictive Regression")
    print("=" * 60)
    
    # Sample data: Predicting house prices
    data = [
        {"sqft": 1500, "bedrooms": 3, "age": 10, "price": 250000},
        {"sqft": 2000, "bedrooms": 4, "age": 5, "price": 350000},
        {"sqft": 1200, "bedrooms": 2, "age": 20, "price": 180000},
        {"sqft": 1800, "bedrooms": 3, "age": 8, "price": 300000},
        {"sqft": 2500, "bedrooms": 5, "age": 2, "price": 450000},
    ] * 20  # 100 records
    
    result = analyze_and_plan(
        data=data,
        objective="Predict house price based on features",
        target_column="price",
        feature_columns=["sqft", "bedrooms", "age"]
    )
    
    print_summary(result)
    return result


def example_classification_analysis():
    """Example: Binary classification."""
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Binary Classification")
    print("=" * 60)
    
    # Sample data: Customer churn prediction
    data = [
        {"tenure": 12, "monthly_charges": 50, "contract": "month", "churned": 0},
        {"tenure": 24, "monthly_charges": 75, "contract": "year", "churned": 0},
        {"tenure": 3, "monthly_charges": 80, "contract": "month", "churned": 1},
        {"tenure": 36, "monthly_charges": 60, "contract": "two_year", "churned": 0},
        {"tenure": 6, "monthly_charges": 90, "contract": "month", "churned": 1},
    ] * 30  # 150 records
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_description": "Predict which customers will churn",
        "data": data,
        "target_column": "churned",
        "feature_columns": ["tenure", "monthly_charges"]
    })
    
    print_summary(result)
    return result


def example_multi_group_comparison():
    """Example: Multi-group comparison (ANOVA context)."""
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Multi-Group Comparison")
    print("=" * 60)
    
    # Sample data: Comparing sales across regions
    data = [
        {"region": "North", "sales": 12000}, {"region": "North", "sales": 13500},
        {"region": "North", "sales": 11000}, {"region": "North", "sales": 14000},
        {"region": "North", "sales": 12500}, {"region": "North", "sales": 13000},
        {"region": "South", "sales": 15000}, {"region": "South", "sales": 16500},
        {"region": "South", "sales": 14000}, {"region": "South", "sales": 17000},
        {"region": "South", "sales": 15500}, {"region": "South", "sales": 16000},
        {"region": "East", "sales": 10000}, {"region": "East", "sales": 11500},
        {"region": "East", "sales": 9500}, {"region": "East", "sales": 12000},
        {"region": "East", "sales": 10500}, {"region": "East", "sales": 11000},
        {"region": "West", "sales": 18000}, {"region": "West", "sales": 19500},
        {"region": "West", "sales": 17000}, {"region": "West", "sales": 20000},
        {"region": "West", "sales": 18500}, {"region": "West", "sales": 19000},
    ] * 2  # 48 records
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_description": "Compare sales performance across different regions",
        "data": data,
        "target_column": "sales",
        "group_columns": ["region"]
    })
    
    print_summary(result)
    return result


def example_correlation_analysis():
    """Example: Association analysis."""
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Correlation Analysis")
    print("=" * 60)
    
    # Sample data: Relationship between study time and GPA
    data = [
        {"study_hours": 10, "gpa": 3.2},
        {"study_hours": 15, "gpa": 3.5},
        {"study_hours": 8, "gpa": 2.8},
        {"study_hours": 20, "gpa": 3.8},
        {"study_hours": 12, "gpa": 3.3},
    ] * 10  # 50 records
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_type": ObjectiveCategory.ASSOCIATIONAL,
        "data": data,
        "target_column": "gpa",
        "feature_columns": ["study_hours"]
    })
    
    print_summary(result)
    return result


def example_with_constraints():
    """Example: Using constraints to filter recommendations."""
    print("\n" + "=" * 60)
    print("EXAMPLE 6: With User Constraints")
    print("=" * 60)
    
    data = [
        {"feature1": 2.1, "feature2": 3.5, "outcome": 1},
        {"feature1": 1.8, "feature2": 2.9, "outcome": 0},
        {"feature1": 3.2, "feature2": 4.1, "outcome": 1},
        {"feature1": 1.5, "feature2": 2.5, "outcome": 0},
        {"feature1": 2.8, "feature2": 3.8, "outcome": 1},
    ] * 30  # 150 records
    
    agent = AnalysisPlanningAgent()
    result = agent.run({
        "objective_description": "Classify outcomes",
        "data": data,
        "target_column": "outcome",
        "feature_columns": ["feature1", "feature2"],
        "constraints": {
            "require_interpretability": True,
            "max_complexity": "medium",
            "excluded_methods": ["random_forest_classification"]
        }
    })
    
    print("\n[Constraints Applied]")
    print("- Require interpretability: Yes")
    print("- Max complexity: Medium")
    print("- Excluded: Random Forest")
    
    print_summary(result)
    return result


def print_summary(result):
    """Print a formatted summary of the result."""
    print("\n--- CLASSIFICATION ---")
    obj = result["classified_objective"]
    print(f"Category: {obj['primary_category']}")
    print(f"Subtype: {obj.get('subtype', 'N/A')}")
    print(f"Confidence: {obj['confidence']}")
    
    print("\n--- DATASET ASSESSMENT ---")
    assess = result["dataset_assessment"]
    print(f"Rows: {assess['n_rows']}, Columns: {assess['n_columns']}")
    print(f"Size Category: {assess['size_category']}")
    print(f"Complete Cases: {assess['complete_case_pct']:.1f}%")
    
    print("\n--- RECOMMENDED METHODS ---")
    for method in result["recommended_methods"][:3]:  # Top 3
        print(f"\n{method['rank']}. {method['method_name']}")
        print(f"   Score: {method['suitability_score']}/100")
        print(f"   Justification: {method['justification'][:100]}...")
        if method['assumptions']:
            print(f"   Key Assumptions: {', '.join(method['assumptions'][:2])}")
    
    print("\n--- EXCLUDED METHODS ---")
    for exc in result["excluded_methods"][:3]:  # First 3
        print(f"✗ {exc['method_name']}: {exc['reason'][:80]}...")
    
    print("\n--- DATA GAPS ---")
    if result["data_gaps"]:
        for gap in result["data_gaps"]:
            print(f"⚠ {gap['description']}")
    else:
        print("No significant gaps identified")
    
    print("\n--- SUMMARY ---")
    print(result["summary"])


if __name__ == "__main__":
    # Run all examples
    example_comparative_analysis()
    example_regression_analysis()
    example_classification_analysis()
    example_multi_group_comparison()
    example_correlation_analysis()
    example_with_constraints()
    
    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)
