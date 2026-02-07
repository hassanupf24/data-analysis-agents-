"""
Descriptive Statistics Analyzer

Computes comprehensive descriptive statistics for numeric and categorical columns.
All computations are logged for reproducibility.
"""

from typing import List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from eda_narrator.schemas import (
    EDAConfig,
    DescriptiveStatsReport,
    NumericColumnStats,
    CategoricalColumnStats,
)
from eda_narrator.core.logging import EDALogger, get_logger
from eda_narrator.exceptions import ComputationError


class DescriptiveAnalyzer:
    """
    Computes descriptive statistics for tabular data.
    
    Handles both numeric and categorical columns with appropriate
    statistics for each type.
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
    ) -> DescriptiveStatsReport:
        """
        Compute descriptive statistics for the DataFrame.
        
        Args:
            df: DataFrame to analyze
            config: EDA configuration
            
        Returns:
            DescriptiveStatsReport with all statistics
        """
        start = self.logger.computation_start("descriptive_stats")
        
        try:
            # Filter columns if specified
            columns_to_analyze = self._get_columns_to_analyze(df, config)
            df_filtered = df[columns_to_analyze]
            
            # Identify column types
            numeric_cols, categorical_cols, datetime_cols, boolean_cols = \
                self._classify_columns(df_filtered, config)
            
            # Compute statistics
            numeric_stats = [
                self._compute_numeric_stats(df_filtered[col], col, config)
                for col in numeric_cols
            ]
            
            categorical_stats = [
                self._compute_categorical_stats(df_filtered[col], col, config)
                for col in categorical_cols
            ]
            
            # Build report
            report = DescriptiveStatsReport(
                total_rows=len(df),
                total_columns=len(df.columns),
                numeric_column_count=len(numeric_cols),
                categorical_column_count=len(categorical_cols),
                datetime_column_count=len(datetime_cols),
                boolean_column_count=len(boolean_cols),
                memory_usage_bytes=df.memory_usage(deep=True).sum(),
                numeric_stats=numeric_stats,
                categorical_stats=categorical_stats,
            )
            
            self.logger.computation_end(
                "descriptive_stats",
                start,
                numeric_columns=len(numeric_cols),
                categorical_columns=len(categorical_cols)
            )
            
            return report
            
        except Exception as e:
            raise ComputationError(
                f"Failed to compute descriptive statistics: {e}",
                details={"error_type": type(e).__name__}
            )
    
    def _get_columns_to_analyze(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> List[str]:
        """Get list of columns to analyze based on config."""
        columns = list(df.columns)
        
        if config.include_columns is not None:
            columns = [c for c in columns if c in config.include_columns]
        
        if config.exclude_columns is not None:
            columns = [c for c in columns if c not in config.exclude_columns]
        
        return columns
    
    def _classify_columns(
        self,
        df: pd.DataFrame,
        config: EDAConfig
    ) -> Tuple[List[str], List[str], List[str], List[str]]:
        """
        Classify columns by type.
        
        Returns:
            Tuple of (numeric_cols, categorical_cols, datetime_cols, boolean_cols)
        """
        numeric_cols = []
        categorical_cols = []
        datetime_cols = []
        boolean_cols = []
        
        for col in df.columns:
            dtype = df[col].dtype
            
            if pd.api.types.is_bool_dtype(dtype):
                boolean_cols.append(col)
            elif pd.api.types.is_datetime64_any_dtype(dtype):
                datetime_cols.append(col)
            elif pd.api.types.is_numeric_dtype(dtype):
                # Check if it's really categorical (low cardinality integers)
                unique_count = df[col].nunique()
                if unique_count <= config.max_unique_for_categorical and \
                   pd.api.types.is_integer_dtype(dtype):
                    categorical_cols.append(col)
                else:
                    numeric_cols.append(col)
            else:
                # String or object type
                categorical_cols.append(col)
        
        return numeric_cols, categorical_cols, datetime_cols, boolean_cols
    
    def _compute_numeric_stats(
        self,
        series: pd.Series,
        column_name: str,
        config: EDAConfig
    ) -> NumericColumnStats:
        """Compute descriptive statistics for a numeric column."""
        # Handle missing values
        non_null = series.dropna()
        missing_count = series.isna().sum()
        total_count = len(series)
        
        if len(non_null) == 0:
            # All values are missing
            return NumericColumnStats(
                column=column_name,
                count=0,
                missing_count=int(missing_count),
                missing_percentage=100.0,
                mean=float('nan'),
                median=float('nan'),
                mode=None,
                mode_count=None,
                std=float('nan'),
                variance=float('nan'),
                min=float('nan'),
                max=float('nan'),
                range=float('nan'),
                iqr=float('nan'),
                percentiles={},
                coefficient_of_variation=None,
            )
        
        # Central tendency
        mean_val = float(non_null.mean())
        median_val = float(non_null.median())
        
        # Mode (can have multiple, take first)
        mode_result = non_null.mode()
        mode_val = float(mode_result.iloc[0]) if len(mode_result) > 0 else None
        mode_count = int((non_null == mode_val).sum()) if mode_val is not None else None
        
        # Spread
        std_val = float(non_null.std())
        var_val = float(non_null.var())
        min_val = float(non_null.min())
        max_val = float(non_null.max())
        range_val = max_val - min_val
        
        # Quartiles and IQR
        q1 = float(non_null.quantile(0.25))
        q3 = float(non_null.quantile(0.75))
        iqr_val = q3 - q1
        
        # Percentiles
        percentiles = {}
        for p in config.percentiles:
            percentile_key = f"p{int(p * 100)}"
            percentiles[percentile_key] = float(non_null.quantile(p))
        
        # Coefficient of variation
        cv = None
        if mean_val != 0 and not np.isnan(mean_val):
            cv = abs(std_val / mean_val) * 100  # As percentage
        
        self.logger.column_analyzed(
            column=column_name,
            column_type="numeric",
            analysis_type="descriptive"
        )
        
        return NumericColumnStats(
            column=column_name,
            count=len(non_null),
            missing_count=int(missing_count),
            missing_percentage=round(missing_count / total_count * 100, 2),
            mean=mean_val,
            median=median_val,
            mode=mode_val,
            mode_count=mode_count,
            std=std_val,
            variance=var_val,
            min=min_val,
            max=max_val,
            range=range_val,
            iqr=iqr_val,
            percentiles=percentiles,
            coefficient_of_variation=round(cv, 2) if cv is not None else None,
        )
    
    def _compute_categorical_stats(
        self,
        series: pd.Series,
        column_name: str,
        config: EDAConfig
    ) -> CategoricalColumnStats:
        """Compute descriptive statistics for a categorical column."""
        # Handle missing values
        non_null = series.dropna()
        missing_count = series.isna().sum()
        total_count = len(series)
        
        # Unique values
        unique_count = non_null.nunique()
        
        # Top values
        value_counts = non_null.value_counts()
        top_n = min(10, len(value_counts))  # Top 10 or fewer
        top_values = []
        
        for value, count in value_counts.head(top_n).items():
            percentage = count / len(non_null) * 100 if len(non_null) > 0 else 0
            top_values.append({
                "value": str(value),  # Convert to string for JSON serialization
                "count": int(count),
                "percentage": round(percentage, 2)
            })
        
        # Shannon entropy (diversity measure)
        entropy = None
        if len(non_null) > 0 and unique_count > 1:
            proportions = value_counts / len(non_null)
            entropy = float(stats.entropy(proportions, base=2))
        
        self.logger.column_analyzed(
            column=column_name,
            column_type="categorical",
            analysis_type="descriptive"
        )
        
        return CategoricalColumnStats(
            column=column_name,
            count=len(non_null),
            missing_count=int(missing_count),
            missing_percentage=round(missing_count / total_count * 100, 2) if total_count > 0 else 0,
            unique_count=unique_count,
            top_values=top_values,
            entropy=round(entropy, 4) if entropy is not None else None,
        )
