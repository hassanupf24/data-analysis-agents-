"""
EDA Narrator Agent - Main Agent Implementation

This is the central orchestrator that coordinates all EDA operations.
It maintains a single responsibility: perform structured, evidence-based
exploratory data analysis and produce machine-readable artifacts.

Responsibility Boundary:
- READ data from various sources
- ANALYZE data using descriptive statistics, distribution diagnostics, correlation
- PRODUCE structured reports with clear separation of facts and interpretations
- LOG all operations for reproducibility
- NEVER make causal claims
- NEVER speculate beyond the data

Non-Responsibilities:
- Data cleaning or transformation
- Predictive modeling or feature engineering
- Visualization generation
- Domain-specific inference
- Causal inference
"""

from datetime import datetime, timezone
from typing import Optional
import uuid
import time
import sys

import pandas as pd
import numpy as np
import scipy

from eda_narrator.schemas import (
    EDARequest,
    EDAConfig,
    EDAResult,
    EDAMetadata,
    DescriptiveStatsReport,
    DistributionReport,
    CorrelationReport,
    AnalyticalSummary,
)
from eda_narrator.analyzers import (
    DescriptiveAnalyzer,
    DistributionAnalyzer,
    CorrelationAnalyzer,
)
from eda_narrator.narrator import SummaryNarrator
from eda_narrator.core.logging import EDALogger, get_logger
from eda_narrator.core.io import DataLoader, detect_file_format
from eda_narrator.exceptions import (
    EDANarratorError,
    AnalysisError,
)

# Agent version for reproducibility
__version__ = "1.0.0"


class EDANarratorAgent:
    """
    The main EDA Narrator Agent.
    
    This agent performs structured exploratory data analysis on tabular
    datasets, producing machine-readable artifacts and concise analytical
    summaries grounded in statistical evidence.
    
    Single Responsibility:
        Perform EDA and produce structured, evidence-based reports.
        
    Key Features:
        - Deterministic: Same input always produces same output
        - Auditable: Full logging and metadata for tracing
        - Reproducible: Includes data hashes, timestamps, and environment info
        - Non-speculative: Every claim references a specific statistic
        - No causal claims: Correlation is never presented as causation
    
    Usage:
        ```python
        agent = EDANarratorAgent()
        request = EDARequest(file_path="data.csv")
        result = agent.analyze(request)
        print(result.model_dump_json(indent=2))
        ```
    
    Limitations:
        - EDA only: No predictive modeling or feature engineering
        - Numeric correlations only: Categorical associations not computed
        - No visualizations: Produces structured data, not charts
        - No causal inference: Only reports statistical associations
    """
    
    def __init__(
        self,
        logger: Optional[EDALogger] = None,
        verbose: bool = False,
        json_logging: bool = False
    ):
        """
        Initialize the EDA Narrator Agent.
        
        Args:
            logger: Optional custom logger. If None, creates default.
            verbose: If True, enables debug-level logging.
            json_logging: If True, outputs structured JSON logs.
        """
        import logging
        
        self.logger = logger or get_logger(
            name="eda_narrator",
            level=logging.DEBUG if verbose else logging.INFO,
            json_output=json_logging
        )
        
        # Initialize components
        self.data_loader = DataLoader(logger=self.logger)
        self.descriptive_analyzer = DescriptiveAnalyzer(logger=self.logger)
        self.distribution_analyzer = DistributionAnalyzer(logger=self.logger)
        self.correlation_analyzer = CorrelationAnalyzer(logger=self.logger)
        self.narrator = SummaryNarrator(logger=self.logger)
        
        self.logger.info(
            f"EDANarratorAgent initialized",
            version=__version__
        )
    
    def analyze(self, request: EDARequest) -> EDAResult:
        """
        Perform comprehensive exploratory data analysis.
        
        This method orchestrates all EDA analyses based on the
        configuration and produces a structured result with
        clear separation of facts and interpretations.
        
        Args:
            request: EDARequest with data source and configuration
            
        Returns:
            EDAResult containing all reports and metadata
            
        Raises:
            EDANarratorError: If analysis fails
        """
        # Generate analysis ID
        analysis_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)
        start_timer = time.time()
        
        self.logger.analysis_start(
            analysis_id=analysis_id,
            file_path=request.file_path,
            dataset_name=request.dataset_name
        )
        
        try:
            # Load data
            df = self._load_data(request)
            
            # Compute data hash for reproducibility
            data_hash = DataLoader.compute_data_hash(df)
            
            # Get configuration
            config = request.config
            
            # Perform analyses
            descriptive_report = None
            distribution_report = None
            correlation_report = None
            
            analyses_performed = []
            analyses_skipped = []
            
            # Descriptive statistics
            if config.compute_descriptive:
                descriptive_report = self._run_descriptive_analysis(df, config)
                analyses_performed.append("descriptive_statistics")
            else:
                analyses_skipped.append("descriptive_statistics")
            
            # Distribution diagnostics
            if config.compute_distribution:
                distribution_report = self._run_distribution_analysis(df, config)
                analyses_performed.append("distribution_diagnostics")
            else:
                analyses_skipped.append("distribution_diagnostics")
            
            # Correlation analysis
            if config.compute_correlation:
                correlation_report = self._run_correlation_analysis(df, config)
                analyses_performed.append("correlation_analysis")
            else:
                analyses_skipped.append("correlation_analysis")
            
            # Generate analytical summary
            summary = self.narrator.generate_summary(
                df=df,
                config=config,
                descriptive_report=descriptive_report,
                distribution_report=distribution_report,
                correlation_report=correlation_report,
                dataset_name=request.dataset_name
            )
            
            # Calculate end time and duration
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            # Build metadata
            metadata = self._build_metadata(
                analysis_id=analysis_id,
                request=request,
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                data_hash=data_hash,
            )
            
            # Construct result
            result = EDAResult(
                metadata=metadata,
                descriptive_report=descriptive_report,
                distribution_report=distribution_report,
                correlation_report=correlation_report,
                summary=summary,
                analyses_performed=analyses_performed,
                analyses_skipped=analyses_skipped,
            )
            
            self.logger.analysis_end(
                analysis_id=analysis_id,
                success=True,
                duration_seconds=duration,
                facts_discovered=len(summary.observed_facts)
            )
            
            return result
            
        except Exception as e:
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            self.logger.analysis_end(
                analysis_id=analysis_id,
                success=False,
                duration_seconds=duration
            )
            
            if isinstance(e, EDANarratorError):
                raise
            
            raise AnalysisError(
                f"Analysis failed: {e}",
                details={"analysis_id": analysis_id, "error_type": type(e).__name__}
            ) from e
    
    def _load_data(self, request: EDARequest) -> pd.DataFrame:
        """Load data from the request source."""
        start = self.logger.computation_start("data_loading")
        df = self.data_loader.load(request)
        self.logger.computation_end("data_loading", start, rows=len(df), columns=len(df.columns))
        return df
    
    def _run_descriptive_analysis(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> DescriptiveStatsReport:
        """Run descriptive statistics analysis."""
        start = self.logger.computation_start("descriptive_analysis")
        report = self.descriptive_analyzer.analyze(df, config)
        self.logger.computation_end(
            "descriptive_analysis",
            start,
            numeric_columns=report.numeric_column_count,
            categorical_columns=report.categorical_column_count
        )
        return report
    
    def _run_distribution_analysis(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> DistributionReport:
        """Run distribution diagnostics analysis."""
        start = self.logger.computation_start("distribution_analysis")
        report = self.distribution_analyzer.analyze(df, config)
        self.logger.computation_end(
            "distribution_analysis",
            start,
            columns_analyzed=report.columns_analyzed,
            normal_columns=report.columns_approximately_normal
        )
        return report
    
    def _run_correlation_analysis(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> CorrelationReport:
        """Run correlation analysis."""
        start = self.logger.computation_start("correlation_analysis")
        report = self.correlation_analyzer.analyze(df, config)
        self.logger.computation_end(
            "correlation_analysis",
            start,
            columns_analyzed=report.columns_analyzed,
            strong_correlations=len(report.strong_correlations)
        )
        return report
    
    def _build_metadata(
        self,
        analysis_id: str,
        request: EDARequest,
        start_time: datetime,
        end_time: datetime,
        duration: float,
        data_hash: str
    ) -> EDAMetadata:
        """Build metadata for reproducibility."""
        return EDAMetadata(
            analysis_id=analysis_id,
            request_id=request.request_id,
            analysis_start_utc=start_time,
            analysis_end_utc=end_time,
            duration_seconds=round(duration, 3),
            file_path=request.file_path,
            file_format=detect_file_format(request.file_path).value if request.file_path else None,
            data_hash=data_hash,
            agent_version=__version__,
            config_used=request.config.model_dump(),
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            pandas_version=pd.__version__,
            numpy_version=np.__version__,
            scipy_version=scipy.__version__,
        )
