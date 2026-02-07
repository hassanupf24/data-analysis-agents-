"""
Schema Auditor - Inspects dataset structure and column types.

Responsibility:
- Detect column names and positions
- Identify pandas dtypes and map to high-level categories
- Count unique values per column
- Calculate memory usage
- Collect sample values
"""

from typing import List, Any
import pandas as pd
import numpy as np

from data_quality_auditor.schemas import (
    SchemaReport,
    ColumnSchema,
    DataTypeCategory,
    AuditConfig,
)
from data_quality_auditor.core.logging import AuditLogger


class SchemaAuditor:
    """
    Audits dataset schema and structural properties.
    
    This auditor performs read-only inspection of:
    - Column names and positions
    - Data types (pandas dtype and inferred category)
    - Nullability
    - Unique value counts
    - Sample values
    - Memory usage
    """
    
    def __init__(self, logger: AuditLogger = None):
        """
        Initialize the schema auditor.
        
        Args:
            logger: Optional audit logger
        """
        self.logger = logger
    
    def audit(self, df: pd.DataFrame, config: AuditConfig) -> SchemaReport:
        """
        Perform schema audit on the DataFrame.
        
        Args:
            df: DataFrame to audit
            config: Audit configuration
            
        Returns:
            SchemaReport with structural information
        """
        columns = []
        
        for idx, col_name in enumerate(df.columns):
            col = df[col_name]
            
            # Get pandas dtype
            pandas_dtype = str(col.dtype)
            
            # Infer high-level category
            category = self._infer_category(col)
            
            # Check nullability
            nullable = col.isna().any()
            
            # Count unique values
            unique_count = col.nunique(dropna=True)
            
            # Get sample values (non-null)
            sample_values = self._get_sample_values(col)
            
            columns.append(ColumnSchema(
                name=str(col_name),
                position=idx,
                pandas_dtype=pandas_dtype,
                inferred_category=category,
                nullable=nullable,
                unique_count=unique_count,
                sample_values=sample_values,
            ))
        
        # Calculate memory usage
        memory_usage = df.memory_usage(deep=True).sum()
        
        return SchemaReport(
            row_count=len(df),
            column_count=len(df.columns),
            columns=columns,
            memory_usage_bytes=int(memory_usage),
            index_type=str(df.index.dtype),
        )
    
    def _infer_category(self, series: pd.Series) -> DataTypeCategory:
        """
        Infer high-level data type category from pandas series.
        
        Args:
            series: Pandas series to analyze
            
        Returns:
            DataTypeCategory enum value
        """
        dtype = series.dtype
        
        # Check for numeric types
        if pd.api.types.is_numeric_dtype(dtype):
            return DataTypeCategory.NUMERIC
        
        # Check for boolean
        if pd.api.types.is_bool_dtype(dtype):
            return DataTypeCategory.BOOLEAN
        
        # Check for datetime
        if pd.api.types.is_datetime64_any_dtype(dtype):
            return DataTypeCategory.DATETIME
        
        # Check for categorical
        if pd.api.types.is_categorical_dtype(dtype):
            return DataTypeCategory.CATEGORICAL
        
        # Check for object (string) types
        if pd.api.types.is_object_dtype(dtype) or pd.api.types.is_string_dtype(dtype):
            # Check if it might be mixed types
            non_null = series.dropna()
            if len(non_null) > 0:
                types = set(type(x).__name__ for x in non_null.head(100))
                if len(types) > 1:
                    return DataTypeCategory.MIXED
            return DataTypeCategory.STRING
        
        return DataTypeCategory.UNKNOWN
    
    def _get_sample_values(self, series: pd.Series, n: int = 5) -> List[Any]:
        """
        Get sample non-null values from a series.
        
        Args:
            series: Pandas series
            n: Maximum number of samples
            
        Returns:
            List of sample values (JSON-serializable)
        """
        non_null = series.dropna()
        
        if len(non_null) == 0:
            return []
        
        # Get up to n unique values
        unique_vals = non_null.drop_duplicates().head(n)
        
        # Convert to JSON-serializable types
        samples = []
        for val in unique_vals:
            samples.append(self._to_serializable(val))
        
        return samples
    
    @staticmethod
    def _to_serializable(value: Any) -> Any:
        """
        Convert a value to a JSON-serializable type.
        
        Args:
            value: Any value
            
        Returns:
            JSON-serializable representation
        """
        if pd.isna(value):
            return None
        if isinstance(value, (np.integer, np.floating)):
            return value.item()
        if isinstance(value, np.bool_):
            return bool(value)
        if isinstance(value, (pd.Timestamp, np.datetime64)):
            return str(value)
        if isinstance(value, (bytes, bytearray)):
            return value.decode("utf-8", errors="replace")
        return value
