import pandas as pd
import numpy as np
from src.agent import DataDocumentationAgent

def create_dummy_data():
    # Create a complex dataframe
    df = pd.DataFrame({
        'user_id': range(1001, 1101),  # ID candidate
        'score': np.random.normal(50, 15, 100), # Numeric
        'status': np.random.choice(['Active', 'Inactive', 'Pending'], 100), # Categorical
        'signup_date': pd.date_range(start='2023-01-01', periods=100), # Datetime
        'legacy_id': [str(x) for x in range(100)], # String ID
        'mixed_col': [1, 'two', 3, 'four'] * 25, # Ambiguous Mixed
        'constant_col': ['fixed'] * 100, # Constant warning
        'empty_col': [None] * 100, # Empty warning
        'date_string': ['2023-01-01', '2023-02-01'] * 50 # String looking like date
    })
    
    # Introduce random nulls
    df.loc[5:10, 'score'] = np.nan
    df.loc[0, 'status'] = None
    
    return df

def main():
    df = create_dummy_data()
    agent = DataDocumentationAgent()
    
    # Run analysis
    result = agent.run(df, dataset_name="Test User Data")
    
    # Save outputs
    agent.save_artifacts(result, output_dir="output")
    
    print("\n--- Generated Report Preview ---\n")
    print(result['report_md'][:500] + "...\n(truncated)")

if __name__ == "__main__":
    main()
