"""
Correlation Analyzer

Computes correlation analysis for numeric columns only.
Supports Pearson, Spearman, and Kendall correlation methods.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from eda_narrator.schemas import (
    EDAConfig,
    CorrelationReport,
    CorrelationPair,
    CorrelationMethod,
)
from eda_narrator.core.logging import EDALogger, get_logger
from eda_narrator.exceptions import ComputationError, InsufficientDataError


class CorrelationAnalyzer:
    """
    Analyzes correlations between numeric columns.
    
    IMPORTANT: Correlation does not imply causation.
    All outputs are statistical associations only.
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
    ) -> CorrelationReport:
        """
        Compute correlation analysis for numeric columns.
        
        Args:
            df: DataFrame to analyze
            config: EDA configuration
            
        Returns:
            CorrelationReport with correlation matrix and notable pairs
        """
        start = self.logger.computation_start("correlation_analysis")
        
        try:
            # Get numeric columns only
            numeric_cols = self._get_numeric_columns(df, config)
            
            if len(numeric_cols) < config.min_numeric_for_correlation:
                self.logger.info(
                    f"Insufficient numeric columns for correlation analysis",
                    found=len(numeric_cols),
                    required=config.min_numeric_for_correlation
                )
                return CorrelationReport(
                    method=config.correlation_method,
                    columns_analyzed=len(numeric_cols),
                    column_names=numeric_cols,
                    correlation_matrix={},
                    strong_correlations=[],
                    moderate_correlations=[],
                    strong_threshold=config.correlation_threshold_strong,
                    moderate_threshold=config.correlation_threshold_moderate,
                )
            
            # Select only numeric columns
            numeric_df = df[numeric_cols]
            
            # Compute correlation matrix
            corr_matrix = self._compute_correlation_matrix(
                numeric_df, config.correlation_method
            )
            
            # Convert to nested dict for JSON serialization
            corr_dict = self._matrix_to_dict(corr_matrix)
            
            # Find notable correlations
            strong_corrs, moderate_corrs = self._find_notable_correlations(
                corr_matrix, config
            )
            
            report = CorrelationReport(
                method=config.correlation_method,
                columns_analyzed=len(numeric_cols),
                column_names=numeric_cols,
                correlation_matrix=corr_dict,
                strong_correlations=strong_corrs,
                moderate_correlations=moderate_corrs,
                strong_threshold=config.correlation_threshold_strong,
                moderate_threshold=config.correlation_threshold_moderate,
            )
            
            self.logger.computation_end(
                "correlation_analysis",
                start,
                columns_analyzed=len(numeric_cols),
                strong_pairs=len(strong_corrs),
                moderate_pairs=len(moderate_corrs)
            )
            
            return report
            
        except Exception as e:
            raise ComputationError(
                f"Failed to compute correlations: {e}",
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
    
    def _compute_correlation_matrix(
        self,
        df: pd.DataFrame,
        method: CorrelationMethod
    ) -> pd.DataFrame:
        """Compute the correlation matrix using the specified method."""
        if method == CorrelationMethod.PEARSON:
            return df.corr(method='pearson')
        elif method == CorrelationMethod.SPEARMAN:
            return df.corr(method='spearman')
        elif method == CorrelationMethod.KENDALL:
            return df.corr(method='kendall')
        else:
            # Default to Pearson
            return df.corr(method='pearson')
    
    def _matrix_to_dict(
        self,
        matrix: pd.DataFrame
    ) -> Dict[str, Dict[str, float]]:
        """Convert correlation matrix to nested dictionary."""
        result = {}
        for col in matrix.columns:
            result[col] = {}
            for row in matrix.index:
                val = matrix.loc[row, col]
                # Handle NaN values
                if pd.isna(val):
                    result[col][row] = None
                else:
                    result[col][row] = round(float(val), 4)
        return result
    
    def _find_notable_correlations(
        self,
        corr_matrix: pd.DataFrame,
        config: EDAConfig
    ) -> Tuple[List[CorrelationPair], List[CorrelationPair]]:
        """Find correlations above thresholds."""
        strong_pairs = []
        moderate_pairs = []
        
        # Get unique pairs (upper triangle only, excluding diagonal)
        cols = corr_matrix.columns.tolist()
        
        for i, col1 in enumerate(cols):
            for col2 in cols[i+1:]:
                corr_val = corr_matrix.loc[col1, col2]
                
                # Skip NaN values
                if pd.isna(corr_val):
                    continue
                
                abs_corr = abs(corr_val)
                
                # Classify strength
                if abs_corr >= config.correlation_threshold_strong:
                    strength = "strong"
                elif abs_corr >= config.correlation_threshold_moderate:
                    strength = "moderate"
                else:
                    continue  # Skip weak correlations
                
                # Determine direction
                if corr_val > 0:
                    direction = "positive"
                elif corr_val < 0:
                    direction = "negative"
                else:
                    direction = "none"
                
                pair = CorrelationPair(
                    column_1=col1,
                    column_2=col2,
                    correlation=round(float(corr_val), 4),
                    abs_correlation=round(float(abs_corr), 4),
                    strength=strength,
                    direction=direction,
                    p_value=None,  # Not computing p-values by default
                    is_significant=None,
                )
                
                if strength == "strong":
                    strong_pairs.append(pair)
                else:
                    moderate_pairs.append(pair)
        
        # Sort by absolute correlation (descending)
        strong_pairs.sort(key=lambda x: x.abs_correlation, reverse=True)
        moderate_pairs.sort(key=lambda x: x.abs_correlation, reverse=True)
        
        return strong_pairs, moderate_pairs
    
    def compute_pairwise_significance(
        self,
        df: pd.DataFrame,
        col1: str,
        col2: str,
        method: CorrelationMethod = CorrelationMethod.PEARSON,
        alpha: float = 0.05
    ) -> Tuple[float, float, bool]:
        """
        Compute correlation with p-value for a specific pair.
        
        Args:
            df: DataFrame
            col1: First column name
            col2: Second column name
            method: Correlation method
            alpha: Significance level
            
        Returns:
            Tuple of (correlation, p_value, is_significant)
        """
        # Drop rows with NaN in either column
        valid_data = df[[col1, col2]].dropna()
        
        if len(valid_data) < 3:
            return float('nan'), float('nan'), False
        
        x = valid_data[col1]
        y = valid_data[col2]
        
        if method == CorrelationMethod.PEARSON:
            corr, p_value = stats.pearsonr(x, y)
        elif method == CorrelationMethod.SPEARMAN:
            corr, p_value = stats.spearmanr(x, y)
        elif method == CorrelationMethod.KENDALL:
            corr, p_value = stats.kendalltau(x, y)
        else:
            corr, p_value = stats.pearsonr(x, y)
        
        return float(corr), float(p_value), p_value < alpha
