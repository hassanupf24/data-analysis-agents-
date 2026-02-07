import pandas as pd
import numpy as np
from statistical_assumption_checker.agent import AssumptionCheckerAgent
from statistical_assumption_checker.schemas import AnalysisType

def test_regression():
    # Linear data
    np.random.seed(42)
    x = np.linspace(0, 10, 100)
    y = 2*x + 5 + np.random.normal(0, 2, 100) # Normal noise
    
    df = pd.DataFrame({'x': x, 'y': y})
    
    payload = {
        "analysis_type": "linear_regression",
        "data": df.to_dict(orient='records'),
        "variables": {
            "target": "y",
            "features": ["x"]
        }
    }
    
    agent = AssumptionCheckerAgent()
    result = agent.run(payload)
    print("Regression Test (Pass):", result['overall_status'])
    for check in result['diagnostics']:
        print(f"  - {check['test_name']}: {check['passed']} ({check['details'][:50]}...)")

def test_regression_outlier():
    # Linear data with one massive outlier
    np.random.seed(42)
    x = np.linspace(0, 10, 100)
    y = 2*x + 5 + np.random.normal(0, 2, 100) 
    y[50] = 500 # Outlier
    
    df = pd.DataFrame({'x': x, 'y': y})
    
    payload = {
        "analysis_type": "linear_regression",
        "data": df.to_dict(orient='records'),
        "variables": {
            "target": "y",
            "features": ["x"]
        }
    }
    
    agent = AssumptionCheckerAgent()
    result = agent.run(payload)
    print("\nRegression Test (Outlier):", result['overall_status'])
    for check in result['diagnostics']:
        print(f"  - {check['test_name']}: {check['passed']}")
        
if __name__ == "__main__":
    test_regression()
    test_regression_outlier()
