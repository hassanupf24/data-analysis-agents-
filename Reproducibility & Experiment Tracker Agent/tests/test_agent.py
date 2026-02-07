import os
import json
import unittest
import shutil
from reproducibility_tracker import ReproducibilityTracker, RiskLevel

class TestReproducibilityTracker(unittest.TestCase):
    def setUp(self):
        self.test_dir = f"test_output_{self._testMethodName}"
        os.makedirs(self.test_dir, exist_ok=True)
        # Create dummy file
        self.dummy_data = os.path.join(self.test_dir, "data.csv")
        with open(self.dummy_data, "w") as f:
            f.write("test")

    def tearDown(self):
        try:
            if os.path.exists(self.test_dir):
                shutil.rmtree(self.test_dir)
        except PermissionError:
            print(f"Warning: Could not delete {self.test_dir}")

    def test_risk_assessment_clean(self):
        tracker = ReproducibilityTracker("test_clean", root_dir=".")
        # Track data
        tracker.track_dataset(self.dummy_data)
        # Track config with seed
        tracker.track_config({"random_seed": 123})
        
        tracker._assess_risks()
        
        issues = [i.description for i in tracker.report.issues]
        self.assertTrue(all("random seed" not in i for i in issues))

    def test_risk_missing_seed(self):
        tracker = ReproducibilityTracker("test_no_seed", root_dir=".")
        tracker.track_dataset(self.dummy_data)
        tracker.track_config({"params": "test"}) # No seed
        
        tracker._assess_risks()
        
        seed_issue = next((i for i in tracker.report.issues if i.issue_type == "SEED_MISSING"), None)
        self.assertIsNotNone(seed_issue)
        self.assertEqual(seed_issue.risk_level, RiskLevel.HIGH)

    def test_risk_no_data(self):
        tracker = ReproducibilityTracker("test_no_data", root_dir=".")
        tracker.track_config({"random_seed": 123})
        
        tracker._assess_risks()
        
        data_issue = next((i for i in tracker.report.issues if i.issue_type == "NO_DATA"), None)
        self.assertIsNotNone(data_issue)
        self.assertEqual(data_issue.risk_level, RiskLevel.MEDIUM)

    def test_report_generation(self):
        tracker = ReproducibilityTracker("test_gen", root_dir=".")
        tracker.track_dataset(self.dummy_data)
        tracker.track_config({"random_seed": 42})
        
        # Output to the unique test dir
        path = tracker.generate_report(output_dir=self.test_dir)
        self.assertTrue(os.path.exists(path))
        
        with open(path) as f:
            data = json.load(f)
            self.assertEqual(data["configuration"]["random_seed"], 42)

if __name__ == "__main__":
    unittest.main()
