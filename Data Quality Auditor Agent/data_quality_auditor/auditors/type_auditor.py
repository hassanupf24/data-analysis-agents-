"""
Type Consistency Auditor - Detects mixed types within columns.

Responsibility:
- Analyze Python types within each column
- Identify columns with multiple types
- Report type distribution and samples
"""

from typing import List, Dict, Any
from collections import Counter
import pandas as pd
import numpy as np

from data_quality_auditor.schemas import (
    TypeConsistencyReport,
    TypeInconsistency,
    AuditConfig,
)
from data_quality_auditor.core.logging import AuditLogger


class TypeConsistencyAuditor:
    """
    Audits type consistency within columns.
    
    Detects when a column contains values of different Python types,
    which may indicate data quality issues.
    """
    
    def __init__(self, logger: AuditLogger = None):
        """
        Initialize the type consistency auditor.
        
        Args:
            logger: Optional audit logger
        """
        self.logger = logger
    
    def audit(self, df: pd.DataFrame, config: AuditConfig) -> TypeConsistencyReport:
        """
        Perform type consistency audit on the DataFrame.
        
        Args:
            df: DataFrame to audit
            config: Audit configuration
            
        Returns:
            TypeConsistencyReport with type consistency information
        """
        total_columns = len(df.columns)
        inconsistencies = []
        
        for col_name in df.columns:
            col = df[col_name]
            inconsistency = self._check_column(col, str(col_name))
            
            if inconsistency is not None:
                inconsistencies.append(inconsistency)
        
        consistent_columns = total_columns - len(inconsistencies)
        
        return TypeConsistencyReport(
            total_columns=total_columns,
            consistent_columns=consistent_columns,
            inconsistent_columns=len(inconsistencies),
            inconsistencies=inconsistencies,
        )
    
    def _check_column(
        self,
        series: pd.Series,
        col_name: str
    ) -> TypeInconsistency | None:
        """
        Check a single column for type consistency.
        
        Args:
            series: Column to check
            col_name: Column name
            
        Returns:
            TypeInconsistency if types are mixed, None otherwise
        """
        # Skip columns that are already strongly typed
        if not pd.api.types.is_object_dtype(series.dtype):
            return None
        
        # Get non-null values
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return None
        
        # Count types
        type_counts = Counter()
        for val in non_null:
            type_name = self._get_type_name(val)
            type_counts[type_name] += 1
        
        # Check if there are multiple types
        if len(type_counts) <= 1:
            return None
        
        # Find dominant type
        dominant_type = type_counts.most_common(1)[0][0]
        total_values = sum(type_counts.values())
        
        # Calculate inconsistent percentage
        inconsistent_count = total_values - type_counts[dominant_type]
        inconsistent_percentage = (inconsistent_count / total_values * 100)
        
        # Get sample of inconsistent values
        sample_inconsistent = self._get_inconsistent_samples(
            series,
            dominant_type,
            max_samples=10
        )
        
        return TypeInconsistency(
            column=col_name,
            detected_types={k: v for k, v in type_counts.items()},
            dominant_type=dominant_type,
            inconsistent_percentage=round(inconsistent_percentage, 2),
            sample_inconsistent=sample_inconsistent,
        )
    
    def _get_type_name(self, value: Any) -> str:
        """
        Get a standardized type name for a value.
        
        Args:
            value: Any value
            
        Returns:
            Type name string
        """
        if pd.isna(value):
            return "null"
        
        # Handle numpy types
        if isinstance(value, np.integer):
            return "int"
        if isinstance(value, np.floating):
            return "float"
        if isinstance(value, np.bool_):
            return "bool"
        
        # Standard Python types
        type_name = type(value).__name__
        
        # Normalize common types
        type_mappings = {
            "str": "str",
            "int": "int",
            "float": "float",
            "bool": "bool",
            "list": "list",
            "dict": "dict",
            "NoneType": "null",
        }
        
        return type_mappings.get(type_name, type_name)
    
    def _get_inconsistent_samples(
        self,
        series: pd.Series,
        dominant_type: str,
        max_samples: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get sample values that don't match the dominant type.
        
        Args:
            series: Column to sample
            dominant_type: The most common type
            max_samples: Maximum samples to return
            
        Returns:
            List of dicts with value, type, and index
        """
        samples = []
        
        for idx, val in series.items():
            if pd.isna(val):
                continue
            
            val_type = self._get_type_name(val)
            
            if val_type != dominant_type:
                # Convert to serializable
                serializable_val = self._to_serializable(val)
                
                samples.append({
                    "index": int(idx) if isinstance(idx, (int, np.integer)) else str(idx),
                    "value": serializable_val,
                    "type": val_type,
                })
                
                if len(samples) >= max_samples:
                    break
        
        return samples
    
    @staticmethod
    def _to_serializable(value: Any) -> Any:
        """Convert value to JSON-serializable type."""
        if pd.isna(value):
            return None
        if isinstance(value, (np.integer, np.floating)):
            return value.item()
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, (list, dict)):
            return str(value)
        return value
