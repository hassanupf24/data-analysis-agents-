import os
import json
import random
from reproducibility_tracker import ReproducibilityTracker

# 1. Setup specific experiment
experiment_name = "demo_analysis_v1"
tracker = ReproducibilityTracker(experiment_name=experiment_name)

print(f"Started tracking experiment: {experiment_name}")

# 2. Create some dummy data to simulate an input file
data_file = "dataset.csv"
with open(data_file, "w") as f:
    f.write("id,value\n1,10\n2,20")

# 3. Track the dataset
print("Tracking dataset...")
tracker.track_dataset(data_file, description="Raw input data")

# 4. Define and track configuration
config = {
    "model_type": "decision_tree",
    "max_depth": 5,
    "random_seed": 42
}
print("Tracking configuration...")
tracker.track_config(config)

# 5. Simulate execution steps
tracker.log_step("Data Loading", {"rows": 2})
tracker.log_step("Preprocessing", {"normalized": True})
tracker.log_step("Training", {"accuracy": 0.95})

# 6. Generate the report
print("Generating reproducibility report...")
report_path = tracker.generate_report()

print(f"\nReport saved to: {report_path}")

# Display the report content for verification
with open(report_path, 'r') as f:
    report_data = json.load(f)
    print("\n--- Report Summary ---")
    print(f"Completeness Score: {report_data['completeness_score']}")
    print(f"Risks Found: {len(report_data['issues'])}")
    for issue in report_data['issues']:
        print(f" - [{issue['risk_level']}] {issue['description']}")
