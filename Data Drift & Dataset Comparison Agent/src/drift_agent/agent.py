import pandas as pd
import numpy as np
import uuid
import datetime
from typing import Union, Optional, List, Dict
from .core import BaseAgent
from .schemas import (
    DriftReport, SchemaComparison, ColumnComparison, 
    DriftMetric, DistributionInfo, RiskLevel, DataType,
    DriftMethod
)
from .stats import check_categorical_drift, check_numerical_drift

class DriftAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="DriftAgent")

    def _infer_dtype(self, series: pd.Series) -> str:
        if pd.api.types.is_numeric_dtype(series):
            return DataType.NUMERIC
        if pd.api.types.is_datetime64_any_dtype(series):
            return DataType.DATETIME
        return DataType.CATEGORICAL

    def _get_distribution_info(self, series: pd.Series, dtype: str) -> DistributionInfo:
        info = DistributionInfo()
        clean = series.dropna()
        
        if dtype == DataType.NUMERIC:
            if len(clean) > 0:
                info.mean = float(clean.mean())
                info.std = float(clean.std())
                info.min = float(clean.min())
                info.max = float(clean.max())
                # approximate quantiles
                qs = clean.quantile([0.25, 0.5, 0.75])
                info.quantiles = {
                    "25%": float(qs[0.25]),
                    "50%": float(qs[0.5]),
                    "75%": float(qs[0.75])
                }
        
        # for both numeric (if low cardinality?) and categorical
        # Let's just do top categories for everything if cardinality is reasonable, else top 5
        val_counts = clean.value_counts(normalize=True).head(5)
        info.top_categories = {str(k): float(v) for k, v in val_counts.items()}
        
        return info

    def compare_schemas(self, ref_df: pd.DataFrame, cur_df: pd.DataFrame) -> SchemaComparison:
        ref_cols = set(ref_df.columns)
        cur_cols = set(cur_df.columns)
        
        added = list(cur_cols - ref_cols)
        removed = list(ref_cols - cur_cols)
        common = list(ref_cols.intersection(cur_cols))
        
        type_mismatches = {}
        for col in common:
            ref_type = str(ref_df[col].dtype)
            cur_type = str(cur_df[col].dtype)
            if ref_type != cur_type:
                # Be more lenient with int vs float or object vs string if compatible? 
                # For now strict check, but generic families are handled in _infer_dtype usually.
                # Let's check strict pandas dtype first.
                type_mismatches[col] = {"reference": ref_type, "current": cur_type}
                
        return SchemaComparison(
            reference_columns=list(ref_df.columns),
            current_columns=list(cur_df.columns),
            added_columns=added,
            removed_columns=removed,
            type_mismatches=type_mismatches
        )

    def run(self, reference_data: Union[pd.DataFrame, str], current_data: Union[pd.DataFrame, str]) -> DriftReport:
        self.logger.info("Starting Drift Analysis run")
        
        # 1. Load Data
        if isinstance(reference_data, str):
            # rudimentary csv loader
            ref_df = pd.read_csv(reference_data)
        else:
            ref_df = reference_data
            
        if isinstance(current_data, str):
            cur_df = pd.read_csv(current_data)
        else:
            cur_df = current_data
            
        self.log_input({"reference_shape": ref_df.shape, "current_shape": cur_df.shape})
        
        # 2. Schema Comparison
        schema_diff = self.compare_schemas(ref_df, cur_df)
        self.logger.info(f"Schema check complete. Added: {len(schema_diff.added_columns)}, Removed: {len(schema_diff.removed_columns)}")
        
        # 3. Column Drift Analysis
        column_comparisons = []
        drifted_count = 0
        
        # Analyze intersection columns
        common_cols = [c for c in ref_df.columns if c in cur_df.columns]
        
        for col in common_cols:
            self.logger.debug(f"Analyzing column: {col}")
            ref_series = ref_df[col]
            cur_series = cur_df[col]
            
            # Infer generic type
            dtype = self._infer_dtype(ref_series)
            
            # Get Dist Info
            ref_dist = self._get_distribution_info(ref_series, dtype)
            cur_dist = self._get_distribution_info(cur_series, dtype)
            
            drift_detected = False
            metrics = []
            
            # Perform Tests based on type
            if dtype == DataType.NUMERIC:
                drift_detected, score, p_val, method = check_numerical_drift(ref_series, cur_series)
                metrics.append(DriftMetric(
                    method=method,
                    score=score,
                    p_value=p_val,
                    threshold=0.1, # PSI threshold implied
                    is_drifted=drift_detected
                ))
            elif dtype == DataType.CATEGORICAL:
                drift_detected, score, p_val, method = check_categorical_drift(ref_series, cur_series)
                metrics.append(DriftMetric(
                    method=method,
                    score=score,
                    p_value=p_val,
                    threshold=0.2, # PSI threshold implied
                    is_drifted=drift_detected
                ))
            else:
                # Timestamp or other - skip drift test for now or heuristic
                pass
            
            if drift_detected:
                drifted_count += 1
                
            column_comparisons.append(ColumnComparison(
                column_name=col,
                column_type=dtype,
                reference_distribution=ref_dist,
                current_distribution=cur_dist,
                drift_metrics=metrics,
                drift_detected=drift_detected,
                risk_contribution=RiskLevel.HIGH if drift_detected else RiskLevel.LOW
            ))
            
        # 4. Overall Risk Assessment
        total_cols = len(common_cols)
        drift_ratio = drifted_count / total_cols if total_cols > 0 else 0
        
        risk = RiskLevel.LOW
        summary = "No meaningful drift detected."
        
        if len(schema_diff.removed_columns) > 0 or len(schema_diff.type_mismatches) > 0:
            risk = RiskLevel.HIGH
            summary = "High risk: Schema changes detected (columns removed or type mismatches)."
        elif drift_ratio > 0.5:
            risk = RiskLevel.CRITICAL
            summary = f"Critical drift: {drift_ratio:.1%} of columns have drifted."
        elif drift_ratio > 0.2:
            risk = RiskLevel.HIGH
            summary = f"High drift: {drift_ratio:.1%} of columns have drifted."
        elif drift_ratio > 0:
            risk = RiskLevel.MEDIUM
            summary = f"Moderate drift: {drifted_count} columns drifted."
            
        # 5. Build Report
        report = DriftReport(
            report_id=str(uuid.uuid4()),
            timestamp=datetime.datetime.now().isoformat(),
            metadata={
                "reference_rows": len(ref_df),
                "current_rows": len(cur_df),
                "columns_analyzed": total_cols
            },
            schema_check=schema_diff,
            column_drifts=column_comparisons,
            overall_drift_detected=(risk != RiskLevel.LOW),
            risk_assessment=risk,
            summary_text=summary,
            assumptions=[
                "Rows are independent and defined by `reference` vs `current` batch.",
                "Drift checks use PSI for magnitude and KS/Chi-Square for significance.",
                "Thresholds: PSI > 0.1 (Num) / 0.2 (Cat) AND P-Value < 0.05 implies drift."
            ],
            limitations=[
                "Does not detect row-wise integrity issues (e.g. data corruption for specific IDs).",
                "High cardinality categorical columns heavily downsampled for metrics."
            ]
        )
        
        self.log_output(report)
        return report

    def to_markdown(self, report: DriftReport) -> str:
        """Converts the DriftReport into a readable Markdown format."""
        
        lines = []
        lines.append(f"# Data Drift Report")
        lines.append(f"**Report ID**: {report.report_id}")
        lines.append(f"**Timestamp**: {report.timestamp}")
        lines.append(f"**Risk Assessment**: {report.risk_assessment.value.upper()}")
        lines.append(f"**Overall Summary**: {report.summary_text}")
        lines.append("")
        
        # Schema Check
        lines.append("## 1. Schema Check")
        schema = report.schema_check
        lines.append(f"- **Columns Analyzed**: {len(schema.reference_columns)}")
        lines.append(f"- **Added**: {len(schema.added_columns)} {schema.added_columns if schema.added_columns else ''}")
        lines.append(f"- **Removed**: {len(schema.removed_columns)} {schema.removed_columns if schema.removed_columns else ''}")
        if schema.type_mismatches:
            lines.append(f"- **Type Mismatches**: {len(schema.type_mismatches)}")
            for col, types in schema.type_mismatches.items():
                lines.append(f"  - `{col}`: {types['reference']} -> {types['current']}")
        else:
            lines.append("- **Type Mismatches**: None")
        lines.append("")
        
        # Column Details Table
        lines.append("## 2. Column Comparison Summary")
        lines.append("| Column | Type | Status | Method | Score | P-Value |")
        lines.append("|---|---|---|---|---|---|")
        
        for col in report.column_drifts:
            status = "**DRIFT DETECTED**" if col.drift_detected else "Stable"
            # Get primary metric
            metric = col.drift_metrics[0] if col.drift_metrics else None
            score = f"{metric.score:.4f}" if metric else "N/A"
            pval = f"{metric.p_value:.4f}" if metric and metric.p_value is not None else "N/A"
            method = metric.method.value if metric else "N/A"
            
            lines.append(f"| {col.column_name} | {col.column_type.value} | {status} | {method} | {score} | {pval} |")
            
        lines.append("")
        
        # Limitations
        lines.append("## 3. Assumptions & Limitations")
        for limit in report.limitations:
            lines.append(f"- {limit}")
            
        return "\n".join(lines)

if __name__ == "__main__":
    # Integration test / Demo if run directly
    print("Running DriftAgent Demo...")
    agent = DriftAgent()
    
    # Generate Dummy Data
    np.random.seed(42)
    
    # Reference: Standard Normal
    df_ref = pd.DataFrame({
        "age": np.random.normal(30, 5, 1000),
        "income": np.random.exponential(50000, 1000),
        "category": np.random.choice(["A", "B", "C"], 1000, p=[0.5, 0.3, 0.2])
    })
    
    # Current: Shifted Data (Drifted)
    df_cur = pd.DataFrame({
        "age": np.random.normal(35, 5, 1000), # Mean shift 30 -> 35
        "income": np.random.exponential(50000, 1000), # No drift
        "category": np.random.choice(["A", "B", "C"], 1000, p=[0.2, 0.5, 0.3]) # Proportion shift
    })
    
    report = agent.run(df_ref, df_cur)
    
    # Output Markdown
    print("\n" + "="*50 + "\n")
    print(agent.to_markdown(report))
    print("\n" + "="*50 + "\n")


