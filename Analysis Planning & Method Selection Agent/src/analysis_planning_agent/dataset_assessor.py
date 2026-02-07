"""
Dataset Assessor for the Analysis Planning Agent.

Evaluates dataset suitability for various analytical methods.
Performs type inference, quality assessment, and readiness checks.
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Dict, Any, Tuple
from collections import Counter

from .schemas import (
    DatasetAssessment,
    ColumnProfile,
    VariableType
)
from .knowledge_base import get_sample_size_category


class DatasetAssessor:
    """
    Assesses dataset characteristics for analysis readiness.
    
    Performs:
    - Variable type inference
    - Missing value analysis
    - Sample size evaluation
    - Quality flagging
    """
    
    # Thresholds for type inference
    CATEGORICAL_CARDINALITY_THRESHOLD = 20  # Max unique values for categorical
    IDENTIFIER_UNIQUENESS_THRESHOLD = 0.95  # Min uniqueness ratio for identifiers
    BINARY_VALUES_TYPICAL = {0, 1, True, False, 'yes', 'no', 'Y', 'N', 'true', 'false'}
    
    def __init__(self):
        self.warnings = []
    
    def assess(
        self,
        df: pd.DataFrame,
        target_column: Optional[str] = None,
        group_columns: Optional[List[str]] = None,
        feature_columns: Optional[List[str]] = None
    ) -> DatasetAssessment:
        """
        Perform comprehensive dataset assessment.
        
        Args:
            df: Input DataFrame
            target_column: Name of target/outcome variable
            group_columns: Names of grouping variables
            feature_columns: Names of predictor variables
        
        Returns:
            DatasetAssessment with profiles and quality metrics
        """
        self.warnings = []
        n_rows, n_cols = df.shape
        
        # Profile each column
        profiles = []
        for col in df.columns:
            is_target = col == target_column
            is_group = col in (group_columns or [])
            is_feature = col in (feature_columns or []) if feature_columns else (
                not is_target and not is_group
            )
            
            profile = self._profile_column(df[col], col, is_target, is_group, is_feature)
            profiles.append(profile)
        
        # Calculate complete cases
        n_complete = int(df.dropna().shape[0])
        complete_pct = (n_complete / n_rows * 100) if n_rows > 0 else 0.0
        
        # Quality flags
        quality_flags = self._assess_quality(df, profiles, n_rows)
        
        # Size category
        size_cat = get_sample_size_category(n_rows)
        
        return DatasetAssessment(
            n_rows=n_rows,
            n_columns=n_cols,
            column_profiles=profiles,
            n_complete_cases=n_complete,
            complete_case_pct=round(complete_pct, 2),
            quality_flags=quality_flags,
            size_category=size_cat
        )
    
    def _profile_column(
        self,
        series: pd.Series,
        name: str,
        is_target: bool,
        is_group: bool,
        is_feature: bool
    ) -> ColumnProfile:
        """Create a profile for a single column."""
        n_unique = series.nunique()
        n_missing = int(series.isna().sum())
        n_total = len(series)
        missing_pct = (n_missing / n_total * 100) if n_total > 0 else 0.0
        
        # Infer type
        inferred_type = self._infer_variable_type(series, n_unique, n_total)
        
        # Sample values (non-null)
        non_null = series.dropna()
        sample_vals = non_null.head(5).tolist() if len(non_null) > 0 else []
        
        return ColumnProfile(
            name=name,
            inferred_type=inferred_type,
            n_unique=n_unique,
            n_missing=n_missing,
            missing_pct=round(missing_pct, 2),
            sample_values=sample_vals,
            is_target=is_target,
            is_group=is_group,
            is_feature=is_feature
        )
    
    def _infer_variable_type(
        self,
        series: pd.Series,
        n_unique: int,
        n_total: int
    ) -> VariableType:
        """
        Infer the statistical variable type from data.
        
        Uses heuristics based on dtype, cardinality, and value patterns.
        """
        # Handle empty series
        if n_total == 0 or series.dropna().empty:
            return VariableType.UNKNOWN
        
        # Get pandas dtype
        dtype = series.dtype
        non_null = series.dropna()
        
        # Datetime detection
        if pd.api.types.is_datetime64_any_dtype(dtype):
            return VariableType.DATETIME
        
        # Try to detect datetime from object dtype
        if dtype == object:
            if self._looks_like_datetime(non_null):
                return VariableType.DATETIME
        
        # Numeric types
        if pd.api.types.is_numeric_dtype(dtype):
            uniqueness_ratio = n_unique / n_total if n_total > 0 else 0
            
            # Check for identifier pattern (highly unique numeric)
            # Only treat as identifier if it's integer-like (no decimals)
            is_integer_like = False
            if pd.api.types.is_integer_dtype(dtype):
                is_integer_like = True
            elif pd.api.types.is_float_dtype(dtype):
                # Check if all non-null values are substantial integers
                is_integer_like = (non_null % 1 == 0).all()
            
            if is_integer_like and uniqueness_ratio > self.IDENTIFIER_UNIQUENESS_THRESHOLD:
                return VariableType.IDENTIFIER
            
            # Check for binary
            unique_vals = set(non_null.unique())
            if unique_vals.issubset({0, 1}) and len(unique_vals) <= 2:
                return VariableType.BINARY
            
            # Check for discrete/ordinal vs continuous
            if pd.api.types.is_integer_dtype(dtype):
                # Prefer DISCRETE for integers to allow numerical methods (t-tests, regression)
                # Only use ORDINAL if explicitly ordered categorical (handled later) or very low cardinality
                # For now, we treat all integers as DISCRETE to be permissive for analysis planning
                return VariableType.DISCRETE
            else:
                # Float type
                return VariableType.CONTINUOUS
        
        # Boolean type
        if pd.api.types.is_bool_dtype(dtype):
            return VariableType.BINARY
        
        # Object/String types
        if dtype == object:
            uniqueness_ratio = n_unique / n_total if n_total > 0 else 0
            
            # Check for identifier
            if uniqueness_ratio > self.IDENTIFIER_UNIQUENESS_THRESHOLD:
                return VariableType.IDENTIFIER
            
            # Check for binary categorical
            unique_vals_lower = {str(v).lower() for v in non_null.unique()}
            if len(unique_vals_lower) <= 2:
                if unique_vals_lower.issubset({'yes', 'no', 'y', 'n', 'true', 'false', '1', '0'}):
                    return VariableType.BINARY
            
            # Check for text (long strings)
            if self._looks_like_text(non_null):
                return VariableType.TEXT
            
            # Low cardinality = nominal
            if n_unique <= self.CATEGORICAL_CARDINALITY_THRESHOLD:
                return VariableType.NOMINAL
            else:
                # High cardinality string might be text or identifier
                return VariableType.TEXT
        
        # Categorical dtype
        if pd.api.types.is_categorical_dtype(dtype):
            if series.cat.ordered:
                return VariableType.ORDINAL
            return VariableType.NOMINAL
        
        return VariableType.UNKNOWN
    
    def _looks_like_datetime(self, series: pd.Series) -> bool:
        """Check if string series looks like datetime values."""
        try:
            sample = series.head(min(100, len(series)))
            pd.to_datetime(sample, errors='raise')
            return True
        except (ValueError, TypeError):
            return False
    
    def _looks_like_text(self, series: pd.Series) -> bool:
        """Check if series contains long-form text."""
        sample = series.head(min(50, len(series)))
        avg_length = sample.astype(str).str.len().mean()
        # If average length > 50 chars, likely text
        return avg_length > 50
    
    def _assess_quality(
        self,
        df: pd.DataFrame,
        profiles: List[ColumnProfile],
        n_rows: int
    ) -> List[str]:
        """Assess data quality and generate flags."""
        flags = []
        
        # Check for high missingness
        for profile in profiles:
            if profile.missing_pct > 50:
                flags.append(f"High missingness in '{profile.name}' ({profile.missing_pct:.1f}%)")
            elif profile.missing_pct > 20:
                flags.append(f"Moderate missingness in '{profile.name}' ({profile.missing_pct:.1f}%)")
        
        # Check for constant columns
        for profile in profiles:
            if profile.n_unique == 1:
                flags.append(f"Constant column '{profile.name}' (single value)")
        
        # Check for potential identifiers in wrong role
        for profile in profiles:
            if profile.inferred_type == VariableType.IDENTIFIER:
                if profile.is_feature or profile.is_target:
                    flags.append(f"Potential identifier '{profile.name}' marked as feature/target")
        
        # Check sample size
        if n_rows < 30:
            flags.append(f"Small sample size (n={n_rows}); some methods may be unreliable")
        
        # Check for imbalanced groups
        for profile in profiles:
            if profile.is_group:
                col_data = df[profile.name].dropna()
                value_counts = col_data.value_counts()
                if len(value_counts) >= 2:
                    ratio = value_counts.iloc[0] / value_counts.iloc[-1]
                    if ratio > 5:
                        flags.append(f"Imbalanced groups in '{profile.name}' (ratio {ratio:.1f}:1)")
        
        return flags
    
    def get_target_profile(
        self,
        assessment: DatasetAssessment
    ) -> Optional[ColumnProfile]:
        """Extract the target column profile from assessment."""
        for profile in assessment.column_profiles:
            if profile.is_target:
                return profile
        return None
    
    def get_group_profiles(
        self,
        assessment: DatasetAssessment
    ) -> List[ColumnProfile]:
        """Extract group column profiles from assessment."""
        return [p for p in assessment.column_profiles if p.is_group]
    
    def get_feature_profiles(
        self,
        assessment: DatasetAssessment
    ) -> List[ColumnProfile]:
        """Extract feature column profiles from assessment."""
        return [p for p in assessment.column_profiles if p.is_feature]
    
    def get_group_count(
        self,
        df: pd.DataFrame,
        group_columns: Optional[List[str]]
    ) -> Optional[int]:
        """Get the number of unique groups."""
        if not group_columns:
            return None
        
        if len(group_columns) == 1:
            return df[group_columns[0]].nunique()
        else:
            # Multiple grouping columns - count combinations
            return df.groupby(group_columns).ngroups
    
    def get_group_sizes(
        self,
        df: pd.DataFrame,
        group_columns: List[str]
    ) -> Dict[Any, int]:
        """Get sample size per group."""
        if len(group_columns) == 1:
            return df[group_columns[0]].value_counts().to_dict()
        else:
            return df.groupby(group_columns).size().to_dict()
