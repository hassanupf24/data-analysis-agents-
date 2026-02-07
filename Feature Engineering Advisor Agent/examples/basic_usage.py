import pandas as pd
import numpy as np
import sys
import os

# Add src to path for import
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from feature_engineering_advisor import (
    FeatureEngineeringAdvisor, 
    FeatureEngineeringRequest, 
    ProblemType
)

def create_dummy_data():
    np.random.seed(42)
    n = 1000
    
    df = pd.DataFrame({
        'customer_id': [f'CUST_{i}' for i in range(n)], # ID to drop
        'age': np.random.randint(18, 90, n), # Numerical
        'income': np.random.exponential(scale=50000, size=n), # Skewed Numerical
        'gender': np.random.choice(['M', 'F', 'Other'], n), # Categorical (Low Card)
        'city': np.random.choice([f'City_{i}' for i in range(50)], n), # Categorical (High Card)
        'signup_date': pd.date_range(start='2020-01-01', periods=n, freq='D'), # Datetime
        'churn': np.random.randint(0, 2, n) # Target
    })
    
    # Introduce leakage
    # highly correlated with churn, maybe "cancellation_requested_flag"
    df['leakage_feature'] = df['churn'] * 0.95 + np.random.normal(0, 0.01, n)
    
    return df

def main():
    df = create_dummy_data()
    
    # Define request
    request = FeatureEngineeringRequest(
        target_column='churn',
        problem_type=ProblemType.CLASSIFICATION,
        max_categories_for_one_hot=10
    )
    
    advisor = FeatureEngineeringAdvisor()
    response = advisor.run(df, request)
    
    print("\nXXX ANALYSIS SUMMARY XXX")
    print(response.analysis_summary)
    
    print("\nXXX LEAKAGE ALERTS XXX")
    for alert in response.leakage_alerts:
        print(f"[ALERT] {alert.feature_name}: {alert.risk_level} - {alert.reason}")
        
    print("\nXXX RECOMMENDATIONS XXX")
    for rec in response.recommendations:
        print(f"Feature: {rec.feature_name:<20} | Action: {rec.action.value:<10} | Transform: {rec.recommended_transformation.value}")
        print(f"   -> Rationale: {rec.rationale}")
        print("-" * 80)
        
    print("\nXXX PIPELINE STEPS XXX")
    for step in response.pipeline_steps_suggestion:
        print(f"- {step}")

if __name__ == "__main__":
    main()
