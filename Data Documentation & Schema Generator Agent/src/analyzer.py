import pandas as pd
import numpy as np
from typing import List, Any, Dict
from datetime import datetime
from .schemas import DatasetDocumentation, ColumnProfile

class DatasetAnalyzer:
    def __init__(self, dataframe: pd.DataFrame, dataset_name: str = "Dataset"):
        self.df = dataframe
        self.name = dataset_name

    def analyze(self) -> DatasetDocumentation:
        rows = len(self.df)
        cols = len(self.df.columns)
        memory = self.df.memory_usage(deep=True).sum() / 1024.0 # KB
        
        column_profiles = {}
        pk_candidates = []
        ambiguous = []
        
        for col_name in self.df.columns:
            profile = self._analyze_column(col_name)
            column_profiles[col_name] = profile
            
            if profile.is_unique and profile.null_count == 0:
                pk_candidates.append(col_name)
            
            if profile.warnings:
                # Filter for severe warnings that imply ambiguity
                severe = ["Mixed types", "All values are null", "Constant value"]
                if any(s in w for w in profile.warnings for s in severe):
                    ambiguous.append(col_name)
        
        overview = self._generate_overview(rows, cols, pk_candidates, ambiguous)
        
        return DatasetDocumentation(
            dataset_name=self.name,
            generated_at=datetime.utcnow().isoformat(),
            row_count=rows,
            column_count=cols,
            memory_usage_kb=round(memory, 2),
            columns=column_profiles,
            primary_key_candidates=pk_candidates,
            ambiguous_columns=ambiguous,
            overview_summary=overview
        )

    def _analyze_column(self, col_name: str) -> ColumnProfile:
        series = self.df[col_name]
        total = len(series)
        nulls = series.isnull().sum()
        null_ratio = nulls / total if total > 0 else 0.0
        
        # Uniqueness
        # Use dropna=True for unique counting usually, but let's be explicit
        try:
            n_unique = series.nunique(dropna=True)
            unique_ratio = n_unique / (total - nulls) if (total - nulls) > 0 else 0.0
        except:
            n_unique = 0
            unique_ratio = 0.0
            
        warnings = []
        uncertainty = []
        
        # Raw python type
        dtype = str(series.dtype)
        
        # Heuristic Type Inference
        primary_type = "Unknown"
        stats = {}
        top_freq = None
        
        if total == nulls:
            primary_type = "Empty"
            warnings.append("All values are null")
        
        elif pd.api.types.is_numeric_dtype(series):
            if pd.api.types.is_integer_dtype(series) and unique_ratio == 1.0:
                primary_type = "ID (Integer)"
            elif unique_ratio < 0.05 and n_unique < 50:
                primary_type = "Categorical (Numeric)"
                stats = self._get_numeric_stats(series)
                top_freq = self._get_top_k(series)
            else:
                primary_type = "Numerical"
                stats = self._get_numeric_stats(series)
        
        elif pd.api.types.is_datetime64_any_dtype(series):
            primary_type = "Datetime"
            stats = {
                "min_value": str(series.min()),
                "max_value": str(series.max())
            }
        
        else:
            # Object / String handling
            # Check if it looks like a date
            is_date = False
            try:
                # fast check on sample
                sample = series.dropna().head(10)
                if not sample.empty:
                    pd.to_datetime(sample, errors='raise')
                    is_date = True
            except:
                pass
            
            if is_date:
                primary_type = "Datetime (String parsed)"
                uncertainty.append("Inferred datetime from strings; verify format consistency.")
                # We won't convert the whole column strictly to avoid performance hit on large data, just flag it.
            elif unique_ratio == 1.0:
                primary_type = "ID (String)"
            elif unique_ratio < 0.1 or n_unique < 50:
                primary_type = "Categorical"
                top_freq = self._get_top_k(series)
            else:
                primary_type = "Text / Unstructured"
                # Check for length consistency maybe?
        
        # Check for constants
        if n_unique == 1:
            warnings.append("Constant value")
            
        # Check for mixed types in object
        if dtype == 'object' and primary_type != "Empty":
            # Simple check: are all non-null items the same known type?
            types = series.dropna().apply(type).unique()
            if len(types) > 1:
                warnings.append(f"Mixed types detected: {[t.__name__ for t in types]}")
                primary_type = "Mixed"

        return ColumnProfile(
            name=col_name,
            primary_type=primary_type,
            python_dtype=dtype,
            total_count=total,
            null_count=int(nulls),
            null_ratio=float(round(null_ratio, 4)),
            unique_count=n_unique,
            unique_ratio=float(round(unique_ratio, 4)),
            is_unique=(n_unique == (total - nulls) and nulls == 0),
            min_value=stats.get('min_value'),
            max_value=stats.get('max_value'),
            mean_value=stats.get('mean_value'),
            median_value=stats.get('median_value'),
            mode_value=stats.get('mode_value'),
            top_frequent_values=top_freq,
            warnings=warnings,
            uncertainty_notes=uncertainty
        )

    def _get_numeric_stats(self, series: pd.Series) -> Dict[str, Any]:
        stats = {}
        try:
            stats['min_value'] = float(series.min())
            stats['max_value'] = float(series.max())
            stats['mean_value'] = float(series.mean())
            stats['median_value'] = float(series.median())
        except:
            pass
        return stats

    def _get_top_k(self, series: pd.Series, k=5) -> Dict[str, int]:
        try:
            vc = series.value_counts().head(k)
            # Convert keys to string to ensure JSON serialization
            return {str(k): int(v) for k, v in vc.items()}
        except:
            return {}

    def _generate_overview(self, rows, cols, pk_candidates, ambiguous) -> str:
        summary = f"Dataset contains {rows} rows and {cols} columns. "
        
        if pk_candidates:
            summary += f"Potential primary keys identified: {', '.join(pk_candidates)}. "
        else:
            summary += "No single column qualifies as a primary key (no unique, non-null columns). "
            
        if ambiguous:
            summary += f"WARNING: {len(ambiguous)} columns require attention due to ambiguity ({', '.join(ambiguous)})."
        else:
            summary += "Data structure appears clean with no obvious conceptual ambiguities."
            
        return summary
