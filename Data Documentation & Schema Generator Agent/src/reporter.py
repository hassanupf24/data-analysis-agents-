from .schemas import DatasetDocumentation, ColumnProfile

class MarkdownReporter:
    @staticmethod
    def generate_report(doc: DatasetDocumentation) -> str:
        lines = []
        
        # Title
        lines.append(f"# Data Documentation: {doc.dataset_name}")
        lines.append(f"**Generated At:** {doc.generated_at}")
        lines.append("")
        
        # Overview
        lines.append("## 1. Executive Summary")
        lines.append(doc.overview_summary)
        lines.append("")
        lines.append("| Metric | Value |")
        lines.append("|---|---|")
        lines.append(f"| Row Count | {doc.row_count:,} |")
        lines.append(f"| Column Count | {doc.column_count} |")
        lines.append(f"| Memory Usage | {doc.memory_usage_kb} KB |")
        lines.append("")
        
        # Flags / Risks
        if doc.ambiguous_columns:
            lines.append("## 2. Data Quality Risks & Ambiguities")
            lines.append("> ⚠️ **Attention Required**: The following columns have structural issues or mixed types.")
            lines.append("")
            for col_name in doc.ambiguous_columns:
                col = doc.columns[col_name]
                lines.append(f"- **{col_name}**: {'; '.join(col.warnings)}")
            lines.append("")
        
        # Identifiers
        lines.append("## 3. Identifiers")
        if doc.primary_key_candidates:
            lines.append("The following columns are 100% unique and non-null, making them strong candidates for Primary Keys:")
            for pk in doc.primary_key_candidates:
                lines.append(f"- `{pk}`")
        else:
            lines.append("No single unique identifier found.")
        lines.append("")
        
        # Data Dictionary Table
        lines.append("## 4. Data Dictionary")
        lines.append("| Column | Inferred Type | Missing (%) | Unique | Description / Notes |")
        lines.append("|---|---|---|---|---|")
        
        for name, col in doc.columns.items():
            missing_pct = f"{col.null_ratio * 100:.1f}%"
            unique_str = f"{col.unique_count}"
            if col.is_unique:
                unique_str += " (Unique)"
            
            # Construct description
            desc = []
            if col.min_value is not None and col.max_value is not None:
                desc.append(f"Range: [{col.min_value} - {col.max_value}]")
            if col.top_frequent_values:
                top_vals = ", ".join([f"{k}" for k in list(col.top_frequent_values.keys())[:3]])
                desc.append(f"Examples: {top_vals}...")
            if col.warnings:
                desc.append(f"⚠️ {'; '.join(col.warnings)}")
            if col.uncertainty_notes:
                desc.append(f"❓ {'; '.join(col.uncertainty_notes)}")
                
            desc_str = "<br>".join(desc) if desc else "-"
            
            lines.append(f"| **{name}** | `{col.primary_type}` | {missing_pct} | {unique_str} | {desc_str} |")
            
        lines.append("")
        
        # Detailed Categorical Breakdown (Optional, for heavy categoricals)
        cats = [c for c in doc.columns.values() if "Categorical" in c.primary_type]
        if cats:
            lines.append("## 5. Categorical Value Distributions")
            for col in cats:
                if col.top_frequent_values:
                    lines.append(f"### {col.name}")
                    lines.append("| Value | Count |")
                    lines.append("|---|---|")
                    for val, count in col.top_frequent_values.items():
                        lines.append(f"| {val} | {count} |")
                    lines.append("")

        return "\n".join(lines)
