"""
Missing Values Auditor - Quantifies missing data patterns.

Responsibility:
- Count null/NaN values per column
- Calculate missing percentages
- Identify rows with missing values
- Report complete row counts
"""

from typing import List
import pandas as pd
import numpy as np

from data_quality_auditor.schemas import (
    MissingReport,
    ColumnMissing,
    AuditConfig,
)
from data_quality_auditor.core.logging import AuditLogger


class MissingAuditor:
    """
    Audits missing values in the dataset.
    
    Identifies and quantifies:
    - Null values (None, NaN, NaT)
    - Empty strings (optional)
    - Whitespace-only strings (optional)
    """
    
    def __init__(self, logger: AuditLogger = None):
        """
        Initialize the missing values auditor.
        
        Args:
            logger: Optional audit logger
        """
        self.logger = logger
    
    def audit(self, df: pd.DataFrame, config: AuditConfig) -> MissingReport:
        """
        Perform missing value audit on the DataFrame.
        
        Args:
            df: DataFrame to audit
            config: Audit configuration
            
        Returns:
            MissingReport with missing value statistics
        """
        row_count = len(df)
        col_count = len(df.columns)
        total_cells = row_count * col_count
        
        # Create a mask for all missing values
        missing_mask = self._create_missing_mask(df, config)
        
        # Calculate overall statistics
        total_missing = int(missing_mask.sum().sum())
        overall_missing_percentage = (
            (total_missing / total_cells * 100) if total_cells > 0 else 0.0
        )
        
        # Calculate per-column statistics
        column_details = []
        columns_with_missing = 0
        
        for col_name in df.columns:
            col_missing = missing_mask[col_name]
            missing_count = int(col_missing.sum())
            
            if missing_count > 0:
                columns_with_missing += 1
                
                # Get sample indices
                missing_indices = col_missing[col_missing].index.tolist()[:100]
                
                column_details.append(ColumnMissing(
                    column=str(col_name),
                    missing_count=missing_count,
                    missing_percentage=round(missing_count / row_count * 100, 2) if row_count > 0 else 0.0,
                    missing_indices=missing_indices,
                ))
        
        # Count complete rows
        complete_rows = int((~missing_mask.any(axis=1)).sum())
        
        return MissingReport(
            total_cells=total_cells,
            total_missing=total_missing,
            overall_missing_percentage=round(overall_missing_percentage, 2),
            columns_with_missing=columns_with_missing,
            column_details=column_details,
            complete_row_count=complete_rows,
        )
    
    def _create_missing_mask(
        self,
        df: pd.DataFrame,
        config: AuditConfig
    ) -> pd.DataFrame:
        """
        Create a boolean mask indicating missing values.
        
        Args:
            df: DataFrame to analyze
            config: Configuration for missing value detection
            
        Returns:
            Boolean DataFrame where True indicates missing
        """
        # Start with standard NA detection
        mask = df.isna()
        
        # Optionally treat empty strings as missing
        if config.treat_empty_string_as_missing:
            for col in df.select_dtypes(include=["object", "string"]).columns:
                mask[col] = mask[col] | (df[col] == "")
        
        # Optionally treat whitespace-only strings as missing
        if config.treat_whitespace_as_missing:
            for col in df.select_dtypes(include=["object", "string"]).columns:
                # Check if string and is whitespace only
                is_whitespace = df[col].apply(
                    lambda x: isinstance(x, str) and x.strip() == "" and x != ""
                )
                mask[col] = mask[col] | is_whitespace
        
        return mask
