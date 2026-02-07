import os
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List

from .schemas import (
    ReproducibilityReport, DatasetMetadata, ExperimentConfig, 
    ExecutionStep, RiskLevel, ReproducibilityIssue
)
from .utils import get_system_info, get_git_info, get_installed_packages, get_file_hash

class ReproducibilityTracker:
    def __init__(self, experiment_name: str, root_dir: str = "."):
        self.root_dir = root_dir
        self.report = ReproducibilityReport(
            experiment_id=f"{experiment_name}_{uuid.uuid4().hex[:8]}",
            system_info=get_system_info(),
            dependencies=get_installed_packages(),
            git_info=get_git_info(root_dir)
        )
        self.start_time = datetime.utcnow()

    def track_dataset(self, filepath: str, name: Optional[str] = None, description: Optional[str] = None):
        """Hashes and logs a dataset file."""
        abs_path = os.path.abspath(filepath)
        if not os.path.exists(abs_path):
            self.report.add_issue(
                "DATASET_MISSING",
                f"Dataset file not found: {filepath}",
                RiskLevel.CRITICAL,
                "Ensure dataset exists before tracking."
            )
            return

        checksum, size = get_file_hash(abs_path)
        
        self.report.datasets.append(DatasetMetadata(
            name=name or os.path.basename(filepath),
            filepath=abs_path,
            size_bytes=size,
            checksum_sha256=checksum,
            last_modified=datetime.fromtimestamp(os.path.getmtime(abs_path)),
            description=description
        ))

    def track_config(self, params: Dict[str, Any], config_file: Optional[str] = None):
        """Logs configuration parameters."""
        seed = params.get("seed") or params.get("random_seed") or params.get("random_state")
        self.report.configuration = ExperimentConfig(
            params=params,
            random_seed=int(seed) if seed is not None else None,
            config_file_path=os.path.abspath(config_file) if config_file else None
        )

    def log_step(self, step_name: str, details: Optional[Dict[str, Any]] = None):
        """Logs an execution step."""
        self.report.execution_log.append(ExecutionStep(
            step_name=step_name,
            details=details
        ))

    def _assess_risks(self):
        """Internal method to generate risk assessment."""
        # Check Git
        if not self.report.git_info:
            self.report.add_issue("GIT_MISSING", "Not running inside a git repository", RiskLevel.HIGH, "Initialize git to track code versions.")
        elif self.report.git_info.is_dirty:
            self.report.add_issue("GIT_DIRTY", "Uncommitted changes detected", RiskLevel.CRITICAL, "Commit all changes before running final experiments.")

        # Check Seed
        if not self.report.configuration or self.report.configuration.random_seed is None:
            self.report.add_issue("SEED_MISSING", "No random seed found in configuration", RiskLevel.HIGH, "Set a random seed for deterministic results.")

        # Check Datasets
        if not self.report.datasets:
            self.report.add_issue("NO_DATA", "No datasets tracked", RiskLevel.MEDIUM, "Explicitly track input datasets.")

        # Calculate Completeness Score
        # Simple heuristic: Start at 1.0, deduct for risks.
        score = 1.0
        risk_weights = {RiskLevel.CRITICAL: 0.4, RiskLevel.HIGH: 0.2, RiskLevel.MEDIUM: 0.1, RiskLevel.LOW: 0.05}
        
        for issue in self.report.issues:
            score -= risk_weights.get(issue.risk_level, 0.0)
        
        self.report.completeness_score = max(0.0, score)

    def generate_report(self, output_dir: str = "reproducibility_logs") -> str:
        """Finalizes and saves the reproducibility report."""
        self._assess_risks()
        
        os.makedirs(output_dir, exist_ok=True)
        filename = f"repro_report_{self.report.experiment_id}.json"
        output_path = os.path.join(output_dir, filename)
        
        with open(output_path, "w") as f:
            f.write(self.report.model_dump_json(indent=2))
            
        return output_path
