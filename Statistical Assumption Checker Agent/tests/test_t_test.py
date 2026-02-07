import pandas as pd
import numpy as np
from statistical_assumption_checker.agent import AssumptionCheckerAgent
from statistical_assumption_checker.schemas import AnalysisType

def test_t_test_pass():
    # Generate Normal Data
    np.random.seed(42)
    group_a = np.random.normal(100, 15, 50)
    group_b = np.random.normal(105, 15, 50)
    
    df = pd.DataFrame({
        'score': np.concatenate([group_a, group_b]),
        'group': ['A']*50 + ['B']*50
    })
    
    payload = {
        "analysis_type": "t_test_ind",
        "data": df.to_dict(orient='records'),
        "variables": {
            "target": "score",
            "group": "group"
        }
    }
    
    agent = AssumptionCheckerAgent()
    result = agent.run(payload)
    print("Test 1 (Pass):", result['overall_status'])
    # Expect PASS or WARNING (randomness might fail shapiro slightly, but likely pass)
    for check in result['diagnostics']:
        print(f"  - {check['test_name']}: {check['passed']}")

def test_t_test_fail_variance():
    # Generate Data with unequal variance
    np.random.seed(42)
    group_a = np.random.normal(100, 5, 50) # Low variance
    group_b = np.random.normal(105, 25, 50) # High variance
    
    df = pd.DataFrame({
        'score': np.concatenate([group_a, group_b]),
        'group': ['A']*50 + ['B']*50
    })
    
    payload = {
        "analysis_type": "t_test_ind",
        "data": df.to_dict(orient='records'),
        "variables": {
            "target": "score",
            "group": "group"
        }
    }
    
    agent = AssumptionCheckerAgent()
    result = agent.run(payload)
    print("\nTest 2 (Fail Var):", result['overall_status'])
    for check in result['diagnostics']:
        print(f"  - {check['test_name']}: {check['passed']}")
    print("  Implications:", result['implications'])

if __name__ == "__main__":
    test_t_test_pass()
    test_t_test_fail_variance()
