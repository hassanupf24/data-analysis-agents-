"""
Duplicate Auditor - Detects duplicate rows in the dataset.

Responsibility:
- Identify exact duplicate rows
- Group duplicates together
- Report duplicate counts and percentages
"""

from typing import List, Optional
import pandas as pd

from data_quality_auditor.schemas import (
    DuplicateReport,
    DuplicateGroup,
    AuditConfig,
)
from data_quality_auditor.core.logging import AuditLogger


class DuplicateAuditor:
    """
    Audits duplicate rows in the dataset.
    
    Detects exact row-level duplicates based on all columns
    or a specified subset.
    """
    
    def __init__(self, logger: AuditLogger = None):
        """
        Initialize the duplicate auditor.
        
        Args:
            logger: Optional audit logger
        """
        self.logger = logger
    
    def audit(self, df: pd.DataFrame, config: AuditConfig) -> DuplicateReport:
        """
        Perform duplicate detection on the DataFrame.
        
        Args:
            df: DataFrame to audit
            config: Audit configuration
            
        Returns:
            DuplicateReport with duplicate statistics
        """
        row_count = len(df)
        
        # Determine columns to check
        subset = config.duplicate_subset
        if subset is None:
            columns_checked = list(df.columns)
        else:
            columns_checked = [c for c in subset if c in df.columns]
        
        if not columns_checked:
            # No columns to check
            return DuplicateReport(
                total_rows=row_count,
                duplicate_row_count=0,
                unique_row_count=row_count,
                duplicate_percentage=0.0,
                duplicate_groups=[],
                columns_checked=[],
            )
        
        # Find duplicates
        duplicates_mask = df.duplicated(subset=columns_checked, keep=False)
        duplicate_row_count = int(duplicates_mask.sum())
        unique_row_count = row_count - duplicate_row_count
        
        # Calculate percentage
        duplicate_percentage = (
            (duplicate_row_count / row_count * 100) if row_count > 0 else 0.0
        )
        
        # Group duplicates
        duplicate_groups = self._find_duplicate_groups(
            df,
            columns_checked,
            duplicates_mask,
            max_groups=config.max_duplicate_samples
        )
        
        return DuplicateReport(
            total_rows=row_count,
            duplicate_row_count=duplicate_row_count,
            unique_row_count=unique_row_count,
            duplicate_percentage=round(duplicate_percentage, 2),
            duplicate_groups=duplicate_groups,
            columns_checked=columns_checked,
        )
    
    def _find_duplicate_groups(
        self,
        df: pd.DataFrame,
        columns: List[str],
        duplicates_mask: pd.Series,
        max_groups: int = 100
    ) -> List[DuplicateGroup]:
        """
        Find and group duplicate rows.
        
        Args:
            df: DataFrame
            columns: Columns used for duplicate detection
            duplicates_mask: Boolean mask of duplicate rows
            max_groups: Maximum number of groups to return
            
        Returns:
            List of DuplicateGroup objects
        """
        if not duplicates_mask.any():
            return []
        
        # Get duplicate rows only
        duplicates_df = df[duplicates_mask].copy()
        duplicates_df["_original_idx"] = duplicates_df.index
        
        # Group by the columns used for detection
        groups = []
        
        try:
            # Convert columns to hashable types for grouping
            for col in columns:
                if duplicates_df[col].dtype == 'object':
                    duplicates_df[col] = duplicates_df[col].astype(str)
            
            grouped = duplicates_df.groupby(columns, dropna=False)
            
            for _, group_df in grouped:
                if len(group_df) >= 2:
                    indices = group_df["_original_idx"].tolist()
                    groups.append(DuplicateGroup(
                        indices=indices,
                        count=len(indices)
                    ))
                    
                    if len(groups) >= max_groups:
                        break
        except Exception as e:
            # If grouping fails (e.g., unhashable types), use fallback method
            if self.logger:
                self.logger.warning(
                    f"Fallback duplicate detection: {e}",
                    error_type=type(e).__name__
                )
            
            # Simple fallback: just report that duplicates exist
            pass
        
        return groups
