"""
Outlier Auditor - Detects statistical outliers in numeric columns.

Responsibility:
- Apply robust statistical methods (IQR, Z-Score, MAD)
- Identify outlier values and their positions
- Report statistical bounds and summary statistics
"""

from typing import List, Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np
from scipy import stats

from data_quality_auditor.schemas import (
    OutlierReport,
    ColumnOutliers,
    OutlierMethod,
    AuditConfig,
)
from data_quality_auditor.core.logging import AuditLogger


class OutlierAuditor:
    """
    Audits for statistical outliers in numeric columns.
    
    Supports three robust detection methods:
    - IQR (Interquartile Range): Non-parametric, robust to non-normality
    - Z-Score: Assumes normal distribution
    - MAD (Median Absolute Deviation): Very robust, non-parametric
    """
    
    # Minimum number of values needed for outlier detection
    MIN_VALUES_FOR_DETECTION = 10
    
    def __init__(self, logger: AuditLogger = None):
        """
        Initialize the outlier auditor.
        
        Args:
            logger: Optional audit logger
        """
        self.logger = logger
    
    def audit(self, df: pd.DataFrame, config: AuditConfig) -> OutlierReport:
        """
        Perform outlier detection on the DataFrame.
        
        Args:
            df: DataFrame to audit
            config: Audit configuration
            
        Returns:
            OutlierReport with outlier statistics
        """
        # Select numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        column_details = []
        total_outliers = 0
        columns_with_outliers = 0
        
        for col_name in numeric_cols:
            col = df[col_name]
            
            # Skip columns with insufficient data
            non_null = col.dropna()
            if len(non_null) < self.MIN_VALUES_FOR_DETECTION:
                continue
            
            # Detect outliers using configured method
            outlier_info = self._detect_outliers(
                series=non_null,
                col_name=str(col_name),
                method=config.outlier_method,
                config=config,
                max_samples=config.max_outlier_samples
            )
            
            if outlier_info is not None:
                column_details.append(outlier_info)
                total_outliers += outlier_info.outlier_count
                
                if outlier_info.outlier_count > 0:
                    columns_with_outliers += 1
        
        return OutlierReport(
            numeric_column_count=len(numeric_cols),
            columns_with_outliers=columns_with_outliers,
            total_outliers=total_outliers,
            method_used=config.outlier_method,
            column_details=column_details,
        )
    
    def _detect_outliers(
        self,
        series: pd.Series,
        col_name: str,
        method: OutlierMethod,
        config: AuditConfig,
        max_samples: int
    ) -> Optional[ColumnOutliers]:
        """
        Detect outliers in a single column.
        
        Args:
            series: Non-null numeric series
            col_name: Column name
            method: Detection method
            config: Configuration with thresholds
            max_samples: Maximum outlier samples to return
            
        Returns:
            ColumnOutliers or None if detection fails
        """
        try:
            if method == OutlierMethod.IQR:
                lower, upper, outlier_mask = self._iqr_method(
                    series, config.outlier_threshold_iqr
                )
            elif method == OutlierMethod.ZSCORE:
                lower, upper, outlier_mask = self._zscore_method(
                    series, config.outlier_threshold_zscore
                )
            elif method == OutlierMethod.MAD:
                lower, upper, outlier_mask = self._mad_method(
                    series, config.outlier_threshold_mad
                )
            else:
                return None
            
            # Count outliers
            outlier_count = int(outlier_mask.sum())
            total_count = len(series)
            outlier_percentage = (outlier_count / total_count * 100) if total_count > 0 else 0.0
            
            # Get outlier samples
            outlier_values = self._get_outlier_samples(series, outlier_mask, max_samples)
            
            # Calculate statistics
            statistics = self._compute_statistics(series)
            
            return ColumnOutliers(
                column=col_name,
                method=method,
                outlier_count=outlier_count,
                outlier_percentage=round(outlier_percentage, 2),
                lower_bound=round(lower, 6) if lower is not None and np.isfinite(lower) else None,
                upper_bound=round(upper, 6) if upper is not None and np.isfinite(upper) else None,
                outlier_values=outlier_values,
                statistics=statistics,
            )
            
        except Exception as e:
            if self.logger:
                self.logger.warning(
                    f"Outlier detection failed for {col_name}",
                    error=str(e),
                    method=method.value
                )
            return None
    
    def _iqr_method(
        self,
        series: pd.Series,
        threshold: float = 1.5
    ) -> Tuple[float, float, pd.Series]:
        """
        Detect outliers using the IQR method.
        
        Args:
            series: Numeric series
            threshold: IQR multiplier (default 1.5)
            
        Returns:
            Tuple of (lower_bound, upper_bound, outlier_mask)
        """
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        
        lower = q1 - (threshold * iqr)
        upper = q3 + (threshold * iqr)
        
        outlier_mask = (series < lower) | (series > upper)
        
        return lower, upper, outlier_mask
    
    def _zscore_method(
        self,
        series: pd.Series,
        threshold: float = 3.0
    ) -> Tuple[float, float, pd.Series]:
        """
        Detect outliers using Z-Score method.
        
        Args:
            series: Numeric series
            threshold: Z-score threshold (default 3.0)
            
        Returns:
            Tuple of (lower_bound, upper_bound, outlier_mask)
        """
        mean = series.mean()
        std = series.std()
        
        if std == 0 or np.isnan(std):
            # No variation, no outliers
            return mean, mean, pd.Series(False, index=series.index)
        
        z_scores = np.abs((series - mean) / std)
        outlier_mask = z_scores > threshold
        
        lower = mean - (threshold * std)
        upper = mean + (threshold * std)
        
        return lower, upper, outlier_mask
    
    def _mad_method(
        self,
        series: pd.Series,
        threshold: float = 3.5
    ) -> Tuple[float, float, pd.Series]:
        """
        Detect outliers using Median Absolute Deviation (MAD).
        
        This method is more robust than Z-score for non-normal distributions.
        
        Args:
            series: Numeric series
            threshold: MAD multiplier (default 3.5)
            
        Returns:
            Tuple of (lower_bound, upper_bound, outlier_mask)
        """
        median = series.median()
        mad = np.median(np.abs(series - median))
        
        if mad == 0:
            # Use a different robust scale estimate
            # Fall back to IQR-based estimate
            q1, q3 = series.quantile([0.25, 0.75])
            mad_estimate = (q3 - q1) / 1.35  # IQR to MAD approximation
            if mad_estimate == 0:
                return median, median, pd.Series(False, index=series.index)
            mad = mad_estimate
        
        # Modified Z-score using MAD
        # Constant 0.6745 is the 75th percentile of standard normal
        modified_z_scores = 0.6745 * np.abs(series - median) / mad
        outlier_mask = modified_z_scores > threshold
        
        lower = median - (threshold * mad / 0.6745)
        upper = median + (threshold * mad / 0.6745)
        
        return lower, upper, outlier_mask
    
    def _get_outlier_samples(
        self,
        series: pd.Series,
        outlier_mask: pd.Series,
        max_samples: int
    ) -> List[Dict[str, Any]]:
        """
        Get sample outlier values with their indices.
        
        Args:
            series: Original series
            outlier_mask: Boolean mask of outliers
            max_samples: Maximum samples to return
            
        Returns:
            List of dicts with index and value
        """
        outliers = series[outlier_mask]
        
        samples = []
        for idx, val in outliers.head(max_samples).items():
            samples.append({
                "index": int(idx) if isinstance(idx, (int, np.integer)) else str(idx),
                "value": float(val) if np.isfinite(val) else str(val)
            })
        
        return samples
    
    def _compute_statistics(self, series: pd.Series) -> Dict[str, float]:
        """
        Compute summary statistics for a numeric column.
        
        Args:
            series: Numeric series
            
        Returns:
            Dict of statistics
        """
        stats_dict = {}
        
        try:
            stats_dict["mean"] = round(float(series.mean()), 6)
            stats_dict["median"] = round(float(series.median()), 6)
            stats_dict["std"] = round(float(series.std()), 6)
            stats_dict["min"] = round(float(series.min()), 6)
            stats_dict["max"] = round(float(series.max()), 6)
            stats_dict["q1"] = round(float(series.quantile(0.25)), 6)
            stats_dict["q3"] = round(float(series.quantile(0.75)), 6)
            stats_dict["skewness"] = round(float(series.skew()), 6)
            stats_dict["kurtosis"] = round(float(series.kurtosis()), 6)
        except Exception:
            # If any statistic fails, return what we can
            pass
        
        return stats_dict
