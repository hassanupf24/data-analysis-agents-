import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from pandas.api.types import is_numeric_dtype, is_datetime64_any_dtype, is_string_dtype, is_bool_dtype

from .schemas import (
    FeatureAnalysis, DataType, LeakageAlert, LeakageRiskLevel
)
from .utils import setup_logger

logger = setup_logger()

class DataAnalyzer:
    def __init__(self, df: pd.DataFrame, target_column: Optional[str] = None):
        self.df = df
        self.target_column = target_column
        self.n_rows = len(df)

    def analyze_types(self) -> List[FeatureAnalysis]:
        """
        Analyzes each column to determine its type and basic properties.
        """
        analyses = []
        
        for col in self.df.columns:
            if col == self.target_column:
                continue
                
            series = self.df[col]
            dtype = self._detect_type(series)
            
            missing = series.isna().sum()
            unique = series.nunique()
            
            is_constant = unique <= 1
            # Potential ID if unique count equals row count and it's not a float/continuous value
            # This is a heuristic: Strings/Integers that are unique are likely IDs.
            is_id_candidate = (unique == self.n_rows) and \
                              dtype != DataType.DATETIME and \
                              (not is_numeric_dtype(series) or (is_numeric_dtype(series) and np.issubdtype(series.dtype, np.integer)))

            analysis = FeatureAnalysis(
                feature_name=col,
                detected_type=dtype,
                missing_count=int(missing),
                missing_percentage=float(missing / self.n_rows * 100),
                unique_count=unique,
                is_constant=is_constant,
                is_id_candidate=is_id_candidate
            )
            
            # Additional stats for numerical columns
            if dtype == DataType.NUMERICAL and not is_constant:
                try:
                    analysis.skewness = float(series.skew())
                except Exception:
                    pass # Skewness calculation might fail on edge cases
                
                if self.target_column and self.target_column in self.df.columns:
                    target_series = self.df[self.target_column]
                    if is_numeric_dtype(target_series):
                         # Calc correlation for valid rows
                        valid_df = self.df[[col, self.target_column]].dropna()
                        if len(valid_df) > 1:
                            corr = valid_df[col].corr(valid_df[self.target_column])
                            analysis.correlation_with_target = float(corr) if not pd.isna(corr) else 0.0

            analyses.append(analysis)
            
        return analyses

    def check_leakage(self, analyses: List[FeatureAnalysis], correlation_threshold: float = 0.95) -> List[LeakageAlert]:
        """
        Checks for potential leakage based on correlations and other heuristics.
        """
        alerts = []
        if not self.target_column:
            return alerts

        for analysis in analyses:
            # 1. High Correlation Leakage
            if analysis.correlation_with_target is not None:
                abs_corr = abs(analysis.correlation_with_target)
                if abs_corr > correlation_threshold:
                    # If it's 1.0 or very close, extremely suspicious
                    risk = LeakageRiskLevel.HIGH if abs_corr > 0.99 else LeakageRiskLevel.MEDIUM
                    alerts.append(LeakageAlert(
                        feature_name=analysis.feature_name,
                        risk_level=risk,
                        reason="Extremely high correlation with target",
                        evidence=f"Correlation: {abs_corr:.4f}"
                    ))

            # 2. Sequential/ID Leakage (Simple Heuristic for ID-like columns that shouldn't be predictive but might be if data is sorted)
            # This is harder to prove without training, so we largely rely on user intuition, but we flag 'is_id_candidate' earlier.
            if analysis.is_id_candidate:
                # We generally just advise to drop IDs, but is it *leakage*? 
                # Sometimes IDs correlate with target if target is time-dependent and data is sorted by time.
                pass 

        return alerts

    def _detect_type(self, series: pd.Series) -> DataType:
        if is_bool_dtype(series) or (is_numeric_dtype(series) and series.nunique() == 2 and set(series.dropna().unique()) <= {0, 1}):
            return DataType.BOOLEAN
        if is_numeric_dtype(series):
            return DataType.NUMERICAL
        if is_datetime64_any_dtype(series):
            return DataType.DATETIME
        if is_string_dtype(series):
            # Check if it looks like a categorical data or unstructured text
            # Heuristic: High uniqueness ratio -> Text, Low uniqueness -> Categorical
            unique_ratio = series.nunique() / len(series) if len(series) > 0 else 0
            if unique_ratio > 0.8 and series.nunique() > 100: # Arbitrary heuristic for "Text" vs "Categorical"
                return DataType.TEXT
            return DataType.CATEGORICAL
            
        return DataType.UNKNOWN
