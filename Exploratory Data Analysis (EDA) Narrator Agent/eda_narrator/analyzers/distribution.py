"""
Distribution Analyzer

Computes distribution diagnostics including normality tests,
skewness, and kurtosis for numeric columns.
"""

from typing import List, Optional
import warnings
import numpy as np
import pandas as pd
from scipy import stats

from eda_narrator.schemas import (
    EDAConfig,
    DistributionReport,
    DistributionDiagnostics,
    NormalityTestResult,
    NormalityTest,
    SkewnessCategory,
    KurtosisCategory,
)
from eda_narrator.core.logging import EDALogger, get_logger
from eda_narrator.exceptions import ComputationError


class DistributionAnalyzer:
    """
    Analyzes distribution characteristics of numeric columns.
    
    Computes:
    - Skewness and kurtosis
    - Normality tests (Shapiro-Wilk, D'Agostino, Jarque-Bera)
    - Distribution shape classifications
    """
    
    def __init__(self, logger: Optional[EDALogger] = None):
        """
        Initialize the analyzer.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger or get_logger()
    
    def analyze(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> DistributionReport:
        """
        Analyze distribution characteristics for numeric columns.
        
        Args:
            df: DataFrame to analyze
            config: EDA configuration
            
        Returns:
            DistributionReport with diagnostics
        """
        start = self.logger.computation_start("distribution_analysis")
        
        try:
            # Get numeric columns
            numeric_cols = self._get_numeric_columns(df, config)
            
            if len(numeric_cols) == 0:
                return DistributionReport(
                    columns_analyzed=0,
                    normality_test_used=config.normality_test,
                    alpha_level=config.normality_alpha,
                    diagnostics=[],
                    columns_approximately_normal=0,
                    columns_skewed=0,
                )
            
            # Analyze each column
            diagnostics = []
            normal_count = 0
            skewed_count = 0
            
            for col in numeric_cols:
                diag = self._analyze_column(df[col], col, config)
                diagnostics.append(diag)
                
                if diag.normality_test.is_normal:
                    normal_count += 1
                if diag.skewness_category in [
                    SkewnessCategory.HIGHLY_NEGATIVE,
                    SkewnessCategory.HIGHLY_POSITIVE,
                    SkewnessCategory.MODERATELY_NEGATIVE,
                    SkewnessCategory.MODERATELY_POSITIVE,
                ]:
                    skewed_count += 1
            
            report = DistributionReport(
                columns_analyzed=len(numeric_cols),
                normality_test_used=config.normality_test,
                alpha_level=config.normality_alpha,
                diagnostics=diagnostics,
                columns_approximately_normal=normal_count,
                columns_skewed=skewed_count,
            )
            
            self.logger.computation_end(
                "distribution_analysis",
                start,
                columns_analyzed=len(numeric_cols),
                normal_columns=normal_count
            )
            
            return report
            
        except Exception as e:
            raise ComputationError(
                f"Failed to analyze distributions: {e}",
                details={"error_type": type(e).__name__}
            )
    
    def _get_numeric_columns(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> List[str]:
        """Get numeric columns to analyze."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if config.include_columns is not None:
            numeric_cols = [c for c in numeric_cols if c in config.include_columns]
        
        if config.exclude_columns is not None:
            numeric_cols = [c for c in numeric_cols if c not in config.exclude_columns]
        
        return numeric_cols
    
    def _analyze_column(
        self,
        series: pd.Series,
        column_name: str,
        config: EDAConfig
    ) -> DistributionDiagnostics:
        """Analyze distribution of a single column."""
        # Remove missing values
        data = series.dropna()
        
        if len(data) < 3:
            # Not enough data for distribution analysis
            return self._create_insufficient_data_diagnostics(column_name, config)
        
        # Compute shape metrics
        skewness = float(stats.skew(data))
        kurtosis = float(stats.kurtosis(data))  # Excess kurtosis (Fisher)
        
        # Classify skewness
        skewness_category = self._classify_skewness(skewness)
        
        # Classify kurtosis
        kurtosis_category = self._classify_kurtosis(kurtosis)
        
        # Normality test
        normality_result = self._run_normality_test(data, config)
        
        # Derive observed facts
        observed_facts = self._generate_observed_facts(
            skewness, skewness_category,
            kurtosis, kurtosis_category,
            normality_result
        )
        
        # Theoretical bounds
        theoretical_bounds = self._infer_bounds(data)
        
        self.logger.column_analyzed(
            column=column_name,
            column_type="numeric",
            analysis_type="distribution"
        )
        
        return DistributionDiagnostics(
            column=column_name,
            skewness=round(skewness, 4),
            skewness_category=skewness_category,
            kurtosis=round(kurtosis, 4),
            kurtosis_category=kurtosis_category,
            normality_test=normality_result,
            theoretical_bounds=theoretical_bounds,
            observed_facts=observed_facts,
        )
    
    def _classify_skewness(self, skewness: float) -> SkewnessCategory:
        """Classify skewness value into categories."""
        if skewness < -1:
            return SkewnessCategory.HIGHLY_NEGATIVE
        elif skewness < -0.5:
            return SkewnessCategory.MODERATELY_NEGATIVE
        elif skewness <= 0.5:
            return SkewnessCategory.APPROXIMATELY_SYMMETRIC
        elif skewness <= 1:
            return SkewnessCategory.MODERATELY_POSITIVE
        else:
            return SkewnessCategory.HIGHLY_POSITIVE
    
    def _classify_kurtosis(self, kurtosis: float) -> KurtosisCategory:
        """Classify excess kurtosis into categories."""
        if kurtosis < -1:
            return KurtosisCategory.PLATYKURTIC
        elif kurtosis <= 1:
            return KurtosisCategory.MESOKURTIC
        else:
            return KurtosisCategory.LEPTOKURTIC
    
    def _run_normality_test(
        self,
        data: pd.Series,
        config: EDAConfig
    ) -> NormalityTestResult:
        """Run the configured normality test."""
        # Sample if data is too large (for Shapiro-Wilk)
        test_data = data
        if len(data) > config.max_sample_size_normality:
            test_data = data.sample(
                n=config.max_sample_size_normality,
                random_state=42  # For reproducibility
            )
        
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                
                if config.normality_test == NormalityTest.SHAPIRO:
                    statistic, p_value = stats.shapiro(test_data)
                    test_name = NormalityTest.SHAPIRO
                    
                elif config.normality_test == NormalityTest.DAGOSTINO:
                    # D'Agostino-Pearson requires n >= 20
                    if len(test_data) < 20:
                        statistic, p_value = stats.shapiro(test_data)
                        test_name = NormalityTest.SHAPIRO
                    else:
                        statistic, p_value = stats.normaltest(test_data)
                        test_name = NormalityTest.DAGOSTINO
                        
                elif config.normality_test == NormalityTest.JARQUE_BERA:
                    statistic, p_value = stats.jarque_bera(test_data)
                    test_name = NormalityTest.JARQUE_BERA
                    
                else:
                    # Default to Shapiro-Wilk
                    statistic, p_value = stats.shapiro(test_data)
                    test_name = NormalityTest.SHAPIRO
            
            is_normal = p_value > config.normality_alpha
            
            # Generate interpretation (fact-based, no speculation)
            if is_normal:
                interpretation = (
                    f"p-value ({p_value:.4f}) > α ({config.normality_alpha}): "
                    f"insufficient evidence to reject normality hypothesis"
                )
            else:
                interpretation = (
                    f"p-value ({p_value:.4f}) ≤ α ({config.normality_alpha}): "
                    f"evidence suggests deviation from normality"
                )
            
            return NormalityTestResult(
                test_name=test_name,
                statistic=round(float(statistic), 6),
                p_value=round(float(p_value), 6),
                alpha=config.normality_alpha,
                is_normal=is_normal,
                interpretation=interpretation,
            )
            
        except Exception as e:
            # Return a result indicating test failure
            return NormalityTestResult(
                test_name=config.normality_test,
                statistic=float('nan'),
                p_value=float('nan'),
                alpha=config.normality_alpha,
                is_normal=False,
                interpretation=f"Test failed: {str(e)}",
            )
    
    def _generate_observed_facts(
        self,
        skewness: float,
        skewness_category: SkewnessCategory,
        kurtosis: float,
        kurtosis_category: KurtosisCategory,
        normality: NormalityTestResult
    ) -> List[str]:
        """Generate observed statistical facts."""
        facts = []
        
        # Skewness fact
        facts.append(
            f"Skewness coefficient = {skewness:.4f} "
            f"({skewness_category.value.replace('_', ' ')})"
        )
        
        # Kurtosis fact
        facts.append(
            f"Excess kurtosis = {kurtosis:.4f} "
            f"({kurtosis_category.value})"
        )
        
        # Normality fact
        if normality.p_value >= 0:
            facts.append(
                f"{normality.test_name.value} test: "
                f"statistic = {normality.statistic:.4f}, "
                f"p-value = {normality.p_value:.4f}"
            )
        
        return facts
    
    def _infer_bounds(self, data: pd.Series) -> dict:
        """Infer theoretical bounds from data."""
        bounds = {
            "lower": None,
            "upper": None,
        }
        
        min_val = float(data.min())
        max_val = float(data.max())
        
        # Check if data appears to be bounded below at 0
        if min_val >= 0:
            bounds["lower"] = 0.0
        
        # Check if data appears to be bounded above at 1 (proportions)
        if 0 <= min_val <= 1 and 0 <= max_val <= 1:
            bounds["upper"] = 1.0
        
        return bounds
    
    def _create_insufficient_data_diagnostics(
        self,
        column_name: str,
        config: EDAConfig
    ) -> DistributionDiagnostics:
        """Create diagnostics for columns with insufficient data."""
        return DistributionDiagnostics(
            column=column_name,
            skewness=float('nan'),
            skewness_category=SkewnessCategory.APPROXIMATELY_SYMMETRIC,
            kurtosis=float('nan'),
            kurtosis_category=KurtosisCategory.MESOKURTIC,
            normality_test=NormalityTestResult(
                test_name=config.normality_test,
                statistic=float('nan'),
                p_value=float('nan'),
                alpha=config.normality_alpha,
                is_normal=False,
                interpretation="Insufficient data for normality test (n < 3)",
            ),
            theoretical_bounds={},
            observed_facts=["Insufficient data points for distribution analysis"],
        )
