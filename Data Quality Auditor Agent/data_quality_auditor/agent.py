"""
Data Quality Auditor Agent - Main Agent Implementation

This is the central orchestrator that coordinates all audit operations.
It maintains a single responsibility: perform comprehensive, read-only
quality auditing of tabular datasets.

Responsibility Boundary:
- READ data from various sources
- ANALYZE data quality across multiple dimensions
- PRODUCE structured reports suitable for downstream agents
- LOG all operations for reproducibility
- NEVER modify the input data

Non-Responsibilities:
- Data cleaning or transformation
- Domain-specific inference
- Visualization generation
- Model training or prediction
"""

from datetime import datetime, timezone
from typing import List, Optional
import uuid
import time

import pandas as pd

from data_quality_auditor.schemas import (
    AuditRequest,
    AuditConfig,
    AuditResult,
    AuditMetadata,
    AuditSummary,
    QualityIssue,
    SeverityLevel,
    SchemaReport,
    MissingReport,
    DuplicateReport,
    TypeConsistencyReport,
    OutlierReport,
)
from data_quality_auditor.auditors import (
    SchemaAuditor,
    MissingAuditor,
    DuplicateAuditor,
    TypeConsistencyAuditor,
    OutlierAuditor,
)
from data_quality_auditor.core.logging import AuditLogger, get_logger
from data_quality_auditor.core.io import DataLoader, detect_file_format
from data_quality_auditor.exceptions import (
    DataQualityAuditorError,
    AuditError,
)

# Agent version for reproducibility
__version__ = "1.0.0"


class DataQualityAuditorAgent:
    """
    The main Data Quality Auditor Agent.
    
    This agent performs comprehensive, read-only quality auditing of
    tabular datasets. It orchestrates multiple specialized auditors
    and produces structured reports.
    
    Single Responsibility:
        Audit data quality and produce structured reports.
        
    Key Features:
        - Deterministic: Same input always produces same output
        - Auditable: Full logging and metadata for tracing
        - Reproducible: Includes data hashes and timestamps
        - Non-destructive: Never modifies input data
    
    Usage:
        ```python
        agent = DataQualityAuditorAgent()
        request = AuditRequest(file_path="data.csv")
        result = agent.audit(request)
        print(result.model_dump_json(indent=2))
        ```
    """
    
    def __init__(
        self,
        logger: Optional[AuditLogger] = None,
        verbose: bool = False,
        json_logging: bool = False
    ):
        """
        Initialize the Data Quality Auditor Agent.
        
        Args:
            logger: Optional custom logger. If None, creates default.
            verbose: If True, enables debug-level logging.
            json_logging: If True, outputs structured JSON logs.
        """
        import logging
        
        self.logger = logger or get_logger(
            name="data_quality_auditor",
            level=logging.DEBUG if verbose else logging.INFO,
            json_output=json_logging
        )
        
        # Initialize data loader
        self.data_loader = DataLoader(logger=self.logger)
        
        # Initialize specialized auditors
        self.schema_auditor = SchemaAuditor(logger=self.logger)
        self.missing_auditor = MissingAuditor(logger=self.logger)
        self.duplicate_auditor = DuplicateAuditor(logger=self.logger)
        self.type_auditor = TypeConsistencyAuditor(logger=self.logger)
        self.outlier_auditor = OutlierAuditor(logger=self.logger)
        
        self.logger.info(
            f"DataQualityAuditorAgent initialized",
            version=__version__
        )
    
    def audit(self, request: AuditRequest) -> AuditResult:
        """
        Perform a comprehensive data quality audit.
        
        This method orchestrates all audit checks based on the
        configuration and produces a structured result.
        
        Args:
            request: AuditRequest with data source and configuration
            
        Returns:
            AuditResult containing all audit reports and metadata
            
        Raises:
            DataQualityAuditorError: If audit fails
        """
        # Generate audit ID
        audit_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)
        start_timer = time.time()
        
        self.logger.audit_start(
            audit_id=audit_id,
            file_path=request.file_path
        )
        
        try:
            # Load data
            df = self._load_data(request)
            
            # Compute data hash for reproducibility
            data_hash = DataLoader.compute_data_hash(df)
            
            # Get configuration
            config = request.config
            
            # Perform audits based on configuration
            schema_report = None
            missing_report = None
            duplicate_report = None
            type_report = None
            outlier_report = None
            
            checks_performed = []
            checks_skipped = []
            issues: List[QualityIssue] = []
            
            # Schema inspection
            if config.check_schema:
                schema_report = self._run_schema_audit(df, config)
                checks_performed.append("schema")
                issues.extend(self._issues_from_schema(schema_report))
            else:
                checks_skipped.append("schema")
            
            # Missing values
            if config.check_missing:
                missing_report = self._run_missing_audit(df, config)
                checks_performed.append("missing_values")
                issues.extend(self._issues_from_missing(missing_report))
            else:
                checks_skipped.append("missing_values")
            
            # Duplicates
            if config.check_duplicates:
                duplicate_report = self._run_duplicate_audit(df, config)
                checks_performed.append("duplicates")
                issues.extend(self._issues_from_duplicates(duplicate_report))
            else:
                checks_skipped.append("duplicates")
            
            # Type consistency
            if config.check_type_consistency:
                type_report = self._run_type_audit(df, config)
                checks_performed.append("type_consistency")
                issues.extend(self._issues_from_types(type_report))
            else:
                checks_skipped.append("type_consistency")
            
            # Outliers
            if config.check_outliers:
                outlier_report = self._run_outlier_audit(df, config)
                checks_performed.append("outliers")
                issues.extend(self._issues_from_outliers(outlier_report))
            else:
                checks_skipped.append("outliers")
            
            # Calculate end time and duration
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            # Build metadata
            metadata = AuditMetadata(
                audit_id=audit_id,
                request_id=request.request_id,
                audit_start_utc=start_time,
                audit_end_utc=end_time,
                duration_seconds=round(duration, 3),
                file_path=request.file_path,
                file_format=detect_file_format(request.file_path).value if request.file_path else None,
                data_hash=data_hash,
                agent_version=__version__,
                config_used=config.model_dump(),
            )
            
            # Build summary
            summary = self._build_summary(issues, checks_performed, checks_skipped)
            
            # Construct result
            result = AuditResult(
                metadata=metadata,
                schema_report=schema_report,
                missing_report=missing_report,
                duplicate_report=duplicate_report,
                type_consistency_report=type_report,
                outlier_report=outlier_report,
                summary=summary,
            )
            
            self.logger.audit_end(
                audit_id=audit_id,
                success=True,
                duration_seconds=duration,
                issues_found=len(issues)
            )
            
            return result
            
        except Exception as e:
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            self.logger.audit_end(
                audit_id=audit_id,
                success=False,
                duration_seconds=duration
            )
            
            if isinstance(e, DataQualityAuditorError):
                raise
            
            raise AuditError(
                f"Audit failed: {e}",
                details={"audit_id": audit_id, "error_type": type(e).__name__}
            ) from e
    
    def _load_data(self, request: AuditRequest) -> pd.DataFrame:
        """Load data from the request source."""
        start = self.logger.check_start("data_loading")
        df = self.data_loader.load(request)
        self.logger.check_end("data_loading", start)
        self.logger.info(f"Loaded data", rows=len(df), columns=len(df.columns))
        return df
    
    def _run_schema_audit(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> SchemaReport:
        """Run schema inspection audit."""
        start = self.logger.check_start("schema_audit")
        report = self.schema_auditor.audit(df, config)
        self.logger.check_end("schema_audit", start)
        return report
    
    def _run_missing_audit(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> MissingReport:
        """Run missing values audit."""
        start = self.logger.check_start("missing_audit")
        report = self.missing_auditor.audit(df, config)
        self.logger.check_end("missing_audit", start, issues=report.columns_with_missing)
        return report
    
    def _run_duplicate_audit(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> DuplicateReport:
        """Run duplicate detection audit."""
        start = self.logger.check_start("duplicate_audit")
        report = self.duplicate_auditor.audit(df, config)
        self.logger.check_end(
            "duplicate_audit",
            start,
            issues=1 if report.duplicate_row_count > 0 else 0
        )
        return report
    
    def _run_type_audit(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> TypeConsistencyReport:
        """Run type consistency audit."""
        start = self.logger.check_start("type_consistency_audit")
        report = self.type_auditor.audit(df, config)
        self.logger.check_end("type_consistency_audit", start, issues=report.inconsistent_columns)
        return report
    
    def _run_outlier_audit(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> OutlierReport:
        """Run outlier detection audit."""
        start = self.logger.check_start("outlier_audit")
        report = self.outlier_auditor.audit(df, config)
        self.logger.check_end("outlier_audit", start, issues=report.columns_with_outliers)
        return report
    
    def _issues_from_schema(self, report: SchemaReport) -> List[QualityIssue]:
        """Extract quality issues from schema report."""
        issues = []
        
        # Check for empty dataset
        if report.row_count == 0:
            issues.append(QualityIssue(
                category="schema",
                severity=SeverityLevel.WARNING,
                message="Dataset is empty (0 rows)",
                column=None,
                affected_rows=0
            ))
        
        return issues
    
    def _issues_from_missing(self, report: MissingReport) -> List[QualityIssue]:
        """Extract quality issues from missing values report."""
        issues = []
        
        for col_detail in report.column_details:
            if col_detail.missing_percentage >= 50:
                severity = SeverityLevel.WARNING
            elif col_detail.missing_percentage >= 10:
                severity = SeverityLevel.INFO
            else:
                continue  # Only report significant missing values
            
            issues.append(QualityIssue(
                category="missing_values",
                severity=severity,
                message=f"Column has {col_detail.missing_percentage}% missing values",
                column=col_detail.column,
                affected_rows=col_detail.missing_count
            ))
        
        return issues
    
    def _issues_from_duplicates(self, report: DuplicateReport) -> List[QualityIssue]:
        """Extract quality issues from duplicate report."""
        issues = []
        
        if report.duplicate_row_count > 0:
            if report.duplicate_percentage >= 10:
                severity = SeverityLevel.WARNING
            else:
                severity = SeverityLevel.INFO
            
            issues.append(QualityIssue(
                category="duplicates",
                severity=severity,
                message=f"Found {report.duplicate_row_count} duplicate rows ({report.duplicate_percentage}%)",
                column=None,
                affected_rows=report.duplicate_row_count
            ))
        
        return issues
    
    def _issues_from_types(self, report: TypeConsistencyReport) -> List[QualityIssue]:
        """Extract quality issues from type consistency report."""
        issues = []
        
        for inconsistency in report.inconsistencies:
            if inconsistency.inconsistent_percentage >= 10:
                severity = SeverityLevel.WARNING
            else:
                severity = SeverityLevel.INFO
            
            type_list = ", ".join(inconsistency.detected_types.keys())
            issues.append(QualityIssue(
                category="type_consistency",
                severity=severity,
                message=f"Column has mixed types: {type_list}",
                column=inconsistency.column,
                affected_rows=int(
                    sum(v for k, v in inconsistency.detected_types.items() 
                        if k != inconsistency.dominant_type)
                )
            ))
        
        return issues
    
    def _issues_from_outliers(self, report: OutlierReport) -> List[QualityIssue]:
        """Extract quality issues from outlier report."""
        issues = []
        
        for col_detail in report.column_details:
            if col_detail.outlier_count == 0:
                continue
            
            if col_detail.outlier_percentage >= 5:
                severity = SeverityLevel.WARNING
            else:
                severity = SeverityLevel.INFO
            
            issues.append(QualityIssue(
                category="outliers",
                severity=severity,
                message=f"Column has {col_detail.outlier_count} outliers ({col_detail.outlier_percentage}%)",
                column=col_detail.column,
                affected_rows=col_detail.outlier_count
            ))
        
        return issues
    
    def _build_summary(
        self,
        issues: List[QualityIssue],
        checks_performed: List[str],
        checks_skipped: List[str]
    ) -> AuditSummary:
        """Build the audit summary from collected issues."""
        # Count issues by severity
        critical = sum(1 for i in issues if i.severity == SeverityLevel.CRITICAL)
        warnings = sum(1 for i in issues if i.severity == SeverityLevel.WARNING)
        info = sum(1 for i in issues if i.severity == SeverityLevel.INFO)
        
        # Calculate quality score (simple heuristic)
        # Start at 100, deduct based on issues
        score = 100.0
        score -= critical * 20  # Critical issues heavily penalize
        score -= warnings * 5   # Warnings moderately penalize
        score -= info * 1       # Info slightly penalizes
        score = max(0.0, min(100.0, score))  # Clamp to 0-100
        
        return AuditSummary(
            overall_quality_score=round(score, 1),
            total_issues=len(issues),
            critical_issues=critical,
            warning_issues=warnings,
            info_issues=info,
            issues=issues,
            checks_performed=checks_performed,
            checks_skipped=checks_skipped,
        )
