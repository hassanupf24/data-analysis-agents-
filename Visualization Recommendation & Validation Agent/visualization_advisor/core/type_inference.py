"""
Data Type Inference Utilities

Provides functions to infer semantic data types from pandas data
for visualization recommendations.
"""

from typing import Any, List, Optional, Tuple
import pandas as pd
import numpy as np

from visualization_advisor.schemas import DataType, ColumnInfo


def infer_data_type(series: pd.Series) -> DataType:
    """
    Infer the semantic data type of a pandas Series.
    
    This maps pandas dtypes to visualization-relevant semantic types.
    
    Args:
        series: Input pandas Series
        
    Returns:
        Inferred DataType enum value
    """
    # Handle empty series
    if len(series) == 0 or series.isna().all():
        return DataType.UNKNOWN
    
    # Get pandas dtype
    dtype = series.dtype
    
    # Check for datetime
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return DataType.TEMPORAL
    
    # Check for boolean
    if pd.api.types.is_bool_dtype(dtype):
        return DataType.BINARY
    
    # Check for categorical
    if pd.api.types.is_categorical_dtype(dtype):
        if hasattr(dtype, 'ordered') and dtype.ordered:
            return DataType.ORDINAL
        return DataType.NOMINAL
    
    # Check for numeric types
    if pd.api.types.is_numeric_dtype(dtype):
        unique_count = series.nunique()
        total_count = len(series.dropna())
        
        # Check if it looks like an identifier
        if unique_count == total_count and total_count > 10:
            # Check if sequential integers
            if pd.api.types.is_integer_dtype(dtype):
                sorted_vals = series.dropna().sort_values()
                if (sorted_vals.diff().dropna() == 1).all():
                    return DataType.IDENTIFIER
        
        # Check for binary numeric (0/1)
        unique_values = set(series.dropna().unique())
        if unique_values.issubset({0, 1, 0.0, 1.0}):
            return DataType.BINARY
        
        # Integer with few unique values = discrete
        if pd.api.types.is_integer_dtype(dtype):
            if unique_count <= 20:
                return DataType.DISCRETE
            return DataType.CONTINUOUS
        
        # Float = continuous
        return DataType.CONTINUOUS
    
    # String type - need to analyze content
    if pd.api.types.is_string_dtype(dtype) or dtype == object:
        return _infer_string_type(series)
    
    return DataType.UNKNOWN


def _infer_string_type(series: pd.Series) -> DataType:
    """
    Infer data type for string/object columns.
    
    Args:
        series: String pandas Series
        
    Returns:
        Inferred DataType
    """
    # Drop nulls for analysis
    non_null = series.dropna()
    if len(non_null) == 0:
        return DataType.UNKNOWN
    
    unique_count = non_null.nunique()
    total_count = len(non_null)
    
    # High cardinality (almost all unique) = likely identifier or text
    cardinality = unique_count / total_count if total_count > 0 else 0
    
    if cardinality > 0.9:
        # Check if looks like ID
        sample_values = non_null.head(10).tolist()
        avg_length = np.mean([len(str(v)) for v in sample_values])
        
        if avg_length > 50:
            return DataType.TEXT
        return DataType.IDENTIFIER
    
    # Binary (2 unique values)
    if unique_count == 2:
        return DataType.BINARY
    
    # Check for geographic indicators
    geo_keywords = {'country', 'state', 'city', 'region', 'latitude', 'longitude', 
                    'lat', 'lon', 'lng', 'zip', 'postal'}
    col_name_lower = str(series.name).lower() if series.name else ""
    if any(kw in col_name_lower for kw in geo_keywords):
        return DataType.GEOGRAPHIC
    
    # Check for ordinal-like text (common patterns)
    ordinal_patterns = [
        {'low', 'medium', 'high'},
        {'small', 'medium', 'large'},
        {'poor', 'fair', 'good', 'excellent'},
        {'never', 'rarely', 'sometimes', 'often', 'always'},
        {'disagree', 'neutral', 'agree'},
    ]
    
    unique_lower = {str(v).lower().strip() for v in non_null.unique()}
    for pattern in ordinal_patterns:
        if unique_lower.issubset(pattern) or pattern.issubset(unique_lower):
            return DataType.ORDINAL
    
    # Medium cardinality = nominal
    if unique_count <= 50:
        return DataType.NOMINAL
    
    # High cardinality string = likely text
    return DataType.TEXT


def create_column_info(series: pd.Series, name: Optional[str] = None) -> ColumnInfo:
    """
    Create a ColumnInfo object from a pandas Series.
    
    Args:
        series: Input pandas Series
        name: Optional override for column name
        
    Returns:
        ColumnInfo object with inferred properties
    """
    col_name = name or str(series.name) or "unnamed"
    data_type = infer_data_type(series)
    
    # Basic stats
    total_count = len(series)
    null_count = int(series.isna().sum())
    unique_count = int(series.nunique())
    
    # Sample values
    non_null = series.dropna()
    sample_size = min(10, len(non_null))
    sample_values = non_null.head(sample_size).tolist() if sample_size > 0 else []
    
    # Type-specific metadata
    min_value = None
    max_value = None
    has_negative = None
    is_sorted = None
    categories = None
    
    if data_type in [DataType.CONTINUOUS, DataType.DISCRETE]:
        # Numeric metadata
        numeric_vals = pd.to_numeric(non_null, errors='coerce').dropna()
        if len(numeric_vals) > 0:
            min_value = float(numeric_vals.min())
            max_value = float(numeric_vals.max())
            has_negative = bool((numeric_vals < 0).any())
            is_sorted = bool(numeric_vals.is_monotonic_increasing or 
                           numeric_vals.is_monotonic_decreasing)
    
    elif data_type in [DataType.NOMINAL, DataType.ORDINAL, DataType.BINARY]:
        # Categorical metadata
        if unique_count <= 50:
            categories = list(non_null.unique()[:50])
    
    return ColumnInfo(
        name=col_name,
        data_type=data_type,
        unique_count=unique_count,
        null_count=null_count,
        total_count=total_count,
        sample_values=sample_values[:10],
        min_value=min_value,
        max_value=max_value,
        is_sorted=is_sorted,
        has_negative=has_negative,
        categories=[str(c) for c in categories] if categories else None
    )


def create_column_infos_from_dataframe(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None
) -> List[ColumnInfo]:
    """
    Create ColumnInfo objects for all (or specified) columns in a DataFrame.
    
    Args:
        df: Input DataFrame
        columns: Optional list of column names to process (default: all)
        
    Returns:
        List of ColumnInfo objects
    """
    if columns is None:
        columns = df.columns.tolist()
    
    return [create_column_info(df[col], col) for col in columns if col in df.columns]
