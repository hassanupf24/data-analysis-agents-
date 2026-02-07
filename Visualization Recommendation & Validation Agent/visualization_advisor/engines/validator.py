"""
Visualization Validation Engine

Core logic for validating proposed visualizations against
best practices and identifying misleading patterns.

This module performs comprehensive validation without rendering.
"""

from typing import Dict, List, Optional, Tuple
import logging

from visualization_advisor.schemas import (
    ValidationRequest,
    ProposedVisualization,
    ColumnInfo,
    ValidationResult,
    ValidationIssue,
    ValidationChecklist,
    ChecklistItem,
    DataType,
    AnalyticalIntent,
    ChartType,
    ValidationSeverity,
)
from visualization_advisor.core.logging import AgentLogger


class ValidationEngine:
    """
    Engine for validating proposed visualizations.
    
    Checks for:
    1. Data-chart compatibility
    2. Misleading visual patterns
    3. Axis and scale issues
    4. Encoding appropriateness
    5. Accessibility concerns
    """
    
    def __init__(self, logger: Optional[AgentLogger] = None):
        """Initialize the validation engine."""
        self.logger = logger
        
        # Validation rules organized by category
        self._data_integrity_rules = self._build_data_integrity_rules()
        self._axis_rules = self._build_axis_rules()
        self._encoding_rules = self._build_encoding_rules()
    
    def validate(self, request: ValidationRequest) -> ValidationResult:
        """
        Validate a proposed visualization.
        
        Args:
            request: ValidationRequest with proposed chart and data info
            
        Returns:
            ValidationResult with issues and checklist
        """
        proposed = request.proposed
        columns = request.columns
        intent = request.intent
        
        if self.logger:
            self.logger.debug(
                f"Validating {proposed.chart_type.value} for intent {intent.value}"
            )
        
        issues: List[ValidationIssue] = []
        
        # Run all validation checks
        issues.extend(self._validate_data_chart_compatibility(proposed, columns, intent))
        issues.extend(self._validate_axis_integrity(proposed, columns))
        issues.extend(self._validate_encodings(proposed, columns))
        issues.extend(self._validate_misleading_patterns(proposed, columns, intent))
        issues.extend(self._validate_accessibility(proposed, columns, request.context))
        issues.extend(self._validate_intent_alignment(proposed, columns, intent))
        
        # Build checklist
        checklist = self._build_checklist(proposed, columns, intent, issues)
        
        # Determine overall validity
        has_errors = any(i.severity == ValidationSeverity.ERROR for i in issues)
        is_valid = not has_errors
        
        # Determine highest severity
        if has_errors:
            overall_severity = ValidationSeverity.ERROR
        elif any(i.severity == ValidationSeverity.WARNING for i in issues):
            overall_severity = ValidationSeverity.WARNING
        elif any(i.severity == ValidationSeverity.INFO for i in issues):
            overall_severity = ValidationSeverity.INFO
        else:
            overall_severity = ValidationSeverity.PASS
        
        if self.logger:
            self.logger.debug(
                f"Validation complete: is_valid={is_valid}, issues={len(issues)}"
            )
        
        return ValidationResult(
            request_id=request.request_id,
            is_valid=is_valid,
            overall_severity=overall_severity,
            issues=issues,
            checklist=checklist,
            metadata={
                "chart_type": proposed.chart_type.value,
                "intent": intent.value,
                "column_count": len(columns)
            }
        )
    
    def _validate_data_chart_compatibility(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[ValidationIssue]:
        """Check if data types are compatible with the chart type."""
        issues = []
        chart = proposed.chart_type
        
        # Build column lookup
        col_map = {c.name: c for c in columns}
        
        # Check X column compatibility
        if proposed.x_column and proposed.x_column in col_map:
            x_col = col_map[proposed.x_column]
            issues.extend(self._check_column_chart_compatibility(
                x_col, chart, "x_axis"
            ))
        
        # Check Y column compatibility
        if proposed.y_column and proposed.y_column in col_map:
            y_col = col_map[proposed.y_column]
            issues.extend(self._check_column_chart_compatibility(
                y_col, chart, "y_axis"
            ))
        
        # Chart-specific compatibility checks
        if chart == ChartType.LINE:
            # Line charts need ordered x-axis
            if proposed.x_column and proposed.x_column in col_map:
                x_col = col_map[proposed.x_column]
                if x_col.data_type not in [DataType.TEMPORAL, DataType.ORDINAL, 
                                           DataType.CONTINUOUS, DataType.DISCRETE]:
                    issues.append(ValidationIssue(
                        code="LINE_NOMINAL_X",
                        severity=ValidationSeverity.ERROR,
                        message="Line charts require ordered (temporal/ordinal/numeric) x-axis",
                        affected_element="x_axis",
                        recommendation="Use a bar chart for nominal categories, or sort data"
                    ))
        
        elif chart in [ChartType.PIE, ChartType.DONUT]:
            # Pie charts have strict requirements
            if proposed.y_column and proposed.y_column in col_map:
                y_col = col_map[proposed.y_column]
                if y_col.has_negative:
                    issues.append(ValidationIssue(
                        code="PIE_NEGATIVE_VALUES",
                        severity=ValidationSeverity.ERROR,
                        message="Pie charts cannot represent negative values",
                        affected_element="values",
                        recommendation="Use a bar chart that can show negative values"
                    ))
            
            # Check cardinality
            if proposed.x_column and proposed.x_column in col_map:
                x_col = col_map[proposed.x_column]
                if x_col.unique_count > 7:
                    issues.append(ValidationIssue(
                        code="PIE_TOO_MANY_SLICES",
                        severity=ValidationSeverity.WARNING,
                        message=f"Pie chart has {x_col.unique_count} slices; more than 7 reduces readability",
                        affected_element="slices",
                        recommendation="Combine small categories into 'Other' or use a bar chart"
                    ))
        
        elif chart == ChartType.SCATTER:
            # Scatter plots need numeric columns on both axes
            numeric_types = [DataType.CONTINUOUS, DataType.DISCRETE]
            
            if proposed.x_column and proposed.x_column in col_map:
                x_col = col_map[proposed.x_column]
                if x_col.data_type not in numeric_types:
                    issues.append(ValidationIssue(
                        code="SCATTER_NON_NUMERIC_X",
                        severity=ValidationSeverity.ERROR,
                        message="Scatter plot X-axis should be numeric",
                        affected_element="x_axis",
                        recommendation="Use a different chart type for categorical data"
                    ))
            
            if proposed.y_column and proposed.y_column in col_map:
                y_col = col_map[proposed.y_column]
                if y_col.data_type not in numeric_types:
                    issues.append(ValidationIssue(
                        code="SCATTER_NON_NUMERIC_Y",
                        severity=ValidationSeverity.ERROR,
                        message="Scatter plot Y-axis should be numeric",
                        affected_element="y_axis",
                        recommendation="Use a different chart type for categorical data"
                    ))
        
        return issues
    
    def _check_column_chart_compatibility(
        self,
        column: ColumnInfo,
        chart: ChartType,
        axis: str
    ) -> List[ValidationIssue]:
        """Check a specific column's compatibility with the chart axis."""
        issues = []
        
        # High cardinality warnings
        if column.is_high_cardinality and chart in [
            ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL
        ]:
            if column.unique_count > 30:
                issues.append(ValidationIssue(
                    code="HIGH_CARDINALITY_BAR",
                    severity=ValidationSeverity.WARNING,
                    message=f"Column '{column.name}' has {column.unique_count} categories; chart may be cluttered",
                    affected_element=axis,
                    recommendation="Consider grouping categories or using a different chart type"
                ))
        
        return issues
    
    def _validate_axis_integrity(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo]
    ) -> List[ValidationIssue]:
        """Validate axis configuration for misleading patterns."""
        issues = []
        chart = proposed.chart_type
        col_map = {c.name: c for c in columns}
        
        # Check for truncated Y-axis with bar charts
        if chart in [ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL]:
            if proposed.starts_at_zero is False:
                issues.append(ValidationIssue(
                    code="BAR_TRUNCATED_AXIS",
                    severity=ValidationSeverity.ERROR,
                    message="Bar chart Y-axis should start at zero",
                    affected_element="y_axis",
                    recommendation="Start axis at zero; truncated axes exaggerate differences in bar charts"
                ))
        
        # Check for truncated axis declaration
        if proposed.uses_truncated_axis:
            if chart in [ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL, 
                        ChartType.BAR_STACKED, ChartType.BAR_GROUPED]:
                issues.append(ValidationIssue(
                    code="TRUNCATED_AXIS_BAR",
                    severity=ValidationSeverity.ERROR,
                    message="Truncated axis makes bar chart misleading",
                    affected_element="y_axis",
                    recommendation="Always use zero baseline for bar charts"
                ))
            else:
                issues.append(ValidationIssue(
                    code="TRUNCATED_AXIS_DECLARED",
                    severity=ValidationSeverity.INFO,
                    message="Truncated axis is used; ensure this is clearly labeled",
                    affected_element="y_axis",
                    recommendation="Add clear indication that axis does not start at zero"
                ))
        
        # Check dual axis usage
        if proposed.uses_dual_axis:
            issues.append(ValidationIssue(
                code="DUAL_AXIS_USED",
                severity=ValidationSeverity.WARNING,
                message="Dual-axis charts can be misleading and hard to interpret",
                affected_element="axes",
                recommendation="Consider using two separate charts or normalizing the data"
            ))
        
        # Check logarithmic scale
        if proposed.uses_logarithmic_scale:
            # Check if there are negative values
            for col_name in [proposed.x_column, proposed.y_column]:
                if col_name and col_name in col_map:
                    col = col_map[col_name]
                    if col.has_negative:
                        issues.append(ValidationIssue(
                            code="LOG_SCALE_NEGATIVE",
                            severity=ValidationSeverity.ERROR,
                            message=f"Logarithmic scale cannot handle negative values in '{col_name}'",
                            affected_element="scale",
                            recommendation="Use linear scale for data with negative values"
                        ))
                    if col.min_value is not None and col.min_value == 0:
                        issues.append(ValidationIssue(
                            code="LOG_SCALE_ZERO",
                            severity=ValidationSeverity.ERROR,
                            message=f"Logarithmic scale cannot handle zero values in '{col_name}'",
                            affected_element="scale",
                            recommendation="Exclude or transform zero values before using log scale"
                        ))
            
            # General log scale warning
            issues.append(ValidationIssue(
                code="LOG_SCALE_USED",
                severity=ValidationSeverity.INFO,
                message="Logarithmic scale is used; ensure clear labeling",
                affected_element="scale",
                recommendation="Label axis clearly to indicate logarithmic scale"
            ))
        
        # Check aspect ratio
        if proposed.aspect_ratio is not None:
            if chart == ChartType.LINE:
                # Banking to 45 degrees is best for line charts
                # but extreme ratios are always problematic
                if proposed.aspect_ratio < 0.2 or proposed.aspect_ratio > 5:
                    issues.append(ValidationIssue(
                        code="EXTREME_ASPECT_RATIO",
                        severity=ValidationSeverity.WARNING,
                        message="Extreme aspect ratio can distort trend perception",
                        affected_element="dimensions",
                        recommendation="Use aspect ratio between 0.5 and 2 for accurate trend perception"
                    ))
        
        return issues
    
    def _validate_encodings(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo]
    ) -> List[ValidationIssue]:
        """Validate visual encoding appropriateness."""
        issues = []
        col_map = {c.name: c for c in columns}
        
        # Check color encoding for quantitative data
        if proposed.color_column and proposed.color_column in col_map:
            color_col = col_map[proposed.color_column]
            
            # Too many color categories
            if color_col.data_type in [DataType.NOMINAL, DataType.ORDINAL]:
                if color_col.unique_count > 10:
                    issues.append(ValidationIssue(
                        code="TOO_MANY_COLORS",
                        severity=ValidationSeverity.WARNING,
                        message=f"Color encoding has {color_col.unique_count} categories; exceeds distinguishable limit (~10)",
                        affected_element="color",
                        recommendation="Use a legend with fewer categories or a different encoding"
                    ))
        
        # Check size encoding
        if proposed.size_column and proposed.size_column in col_map:
            size_col = col_map[proposed.size_column]
            
            if size_col.data_type not in [DataType.CONTINUOUS, DataType.DISCRETE]:
                issues.append(ValidationIssue(
                    code="SIZE_NON_NUMERIC",
                    severity=ValidationSeverity.ERROR,
                    message="Size encoding should be used with numeric data only",
                    affected_element="size",
                    recommendation="Use color hue or shape for categorical data"
                ))
            
            if size_col.has_negative:
                issues.append(ValidationIssue(
                    code="SIZE_NEGATIVE_VALUES",
                    severity=ValidationSeverity.ERROR,
                    message="Size encoding cannot represent negative values",
                    affected_element="size",
                    recommendation="Use a diverging color scale or separate positive/negative marks"
                ))
            
            # Size perception warning
            issues.append(ValidationIssue(
                code="SIZE_PERCEPTION",
                severity=ValidationSeverity.INFO,
                message="Size encoding has lower perceptual accuracy than position",
                affected_element="size",
                recommendation="Ensure values are labeled or add a size legend"
            ))
        
        return issues
    
    def _validate_misleading_patterns(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[ValidationIssue]:
        """Check for common misleading visualization patterns."""
        issues = []
        chart = proposed.chart_type
        
        # Pie chart issues
        if chart in [ChartType.PIE, ChartType.DONUT]:
            issues.append(ValidationIssue(
                code="PIE_CHART_ACCURACY",
                severity=ValidationSeverity.INFO,
                message="Pie charts have lower accuracy for value comparison than bar charts",
                affected_element="chart_type",
                recommendation="Consider bar chart for more precise comparison"
            ))
        
        # 3D chart warning (hypothetical - we don't support 3D but validate against it)
        # This would be checked if we had 3D chart types
        
        # Area chart baseline requirements
        if chart in [ChartType.AREA, ChartType.AREA_STACKED]:
            if proposed.starts_at_zero is False:
                issues.append(ValidationIssue(
                    code="AREA_ZERO_BASELINE",
                    severity=ValidationSeverity.ERROR,
                    message="Area charts must start at zero to accurately represent quantities",
                    affected_element="y_axis",
                    recommendation="Use zero baseline or switch to line chart"
                ))
        
        # Stacked bar comparison issues
        if chart == ChartType.BAR_STACKED:
            issues.append(ValidationIssue(
                code="STACKED_BAR_COMPARISON",
                severity=ValidationSeverity.INFO,
                message="In stacked bars, only the bottom segment has a common baseline for accurate comparison",
                affected_element="chart_type",
                recommendation="Use grouped bars if comparing all segments, or small multiples"
            ))
        
        # Check for oversimplification with large data
        col_map = {c.name: c for c in columns}
        for col_name in [proposed.x_column, proposed.y_column]:
            if col_name and col_name in col_map:
                col = col_map[col_name]
                if col.total_count > 10000 and chart in [ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL]:
                    issues.append(ValidationIssue(
                        code="LARGE_DATA_AGGREGATION",
                        severity=ValidationSeverity.INFO,
                        message="Large dataset may require aggregation for clear visualization",
                        affected_element="data",
                        recommendation="Ensure data is properly aggregated before visualization"
                    ))
        
        return issues
    
    def _validate_accessibility(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo],
        context
    ) -> List[ValidationIssue]:
        """Check accessibility requirements."""
        issues = []
        
        # Color-only differentiation warning
        if proposed.color_column:
            issues.append(ValidationIssue(
                code="COLOR_ONLY_ENCODING",
                severity=ValidationSeverity.INFO,
                message="Color is used for differentiation; consider redundant encoding",
                affected_element="color",
                recommendation="Add pattern, shape, or label for colorblind accessibility"
            ))
            
            # Check if colorblind-safe is required
            if context and context.require_colorblind_safe:
                issues.append(ValidationIssue(
                    code="COLORBLIND_REQUIRED",
                    severity=ValidationSeverity.WARNING,
                    message="Colorblind-safe palette is required",
                    affected_element="color",
                    recommendation="Use a colorblind-safe palette (e.g., viridis, colorbrewer)"
                ))
        
        # Screen reader requirements
        if context and context.require_screen_reader_friendly:
            issues.append(ValidationIssue(
                code="SCREEN_READER_REQUIRED",
                severity=ValidationSeverity.INFO,
                message="Screen reader compatibility required",
                affected_element="accessibility",
                recommendation="Ensure alt text. ARIA labels, and data table fallback are provided"
            ))
        
        return issues
    
    def _validate_intent_alignment(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[ValidationIssue]:
        """Check if chart type aligns with stated intent."""
        issues = []
        chart = proposed.chart_type
        
        # Define intent-chart mismatches
        mismatches = {
            AnalyticalIntent.SHOW_TREND: [ChartType.PIE, ChartType.DONUT, ChartType.BAR_HORIZONTAL],
            AnalyticalIntent.COMPARE_VALUES: [ChartType.LINE, ChartType.AREA],
            AnalyticalIntent.SHOW_CORRELATION: [ChartType.PIE, ChartType.BAR_VERTICAL, 
                                                ChartType.BAR_HORIZONTAL, ChartType.LINE],
            AnalyticalIntent.SHOW_DISTRIBUTION: [ChartType.PIE, ChartType.LINE, 
                                                 ChartType.SCATTER],
            AnalyticalIntent.COMPARE_PROPORTIONS: [ChartType.LINE, ChartType.SCATTER],
        }
        
        weak_matches = {
            AnalyticalIntent.SHOW_TREND: [ChartType.BAR_VERTICAL],  # Possible but line is better
            AnalyticalIntent.COMPARE_VALUES: [ChartType.HISTOGRAM],
        }
        
        # Check for mismatches
        if intent in mismatches and chart in mismatches[intent]:
            issues.append(ValidationIssue(
                code="INTENT_CHART_MISMATCH",
                severity=ValidationSeverity.WARNING,
                message=f"Chart type '{chart.value}' is not well-suited for intent '{intent.value}'",
                affected_element="chart_type",
                recommendation=f"Consider a different chart type that better supports {intent.value}"
            ))
        
        # Check for weak matches
        if intent in weak_matches and chart in weak_matches[intent]:
            issues.append(ValidationIssue(
                code="INTENT_WEAK_MATCH",
                severity=ValidationSeverity.INFO,
                message=f"Chart type '{chart.value}' is acceptable but not optimal for '{intent.value}'",
                affected_element="chart_type",
                recommendation="Consider alternative chart types for better clarity"
            ))
        
        return issues
    
    def _build_checklist(
        self,
        proposed: ProposedVisualization,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent,
        issues: List[ValidationIssue]
    ) -> ValidationChecklist:
        """Build a comprehensive validation checklist."""
        
        # Create issue lookup for status determination
        issue_codes = {i.code for i in issues}
        error_codes = {i.code for i in issues if i.severity == ValidationSeverity.ERROR}
        warning_codes = {i.code for i in issues if i.severity == ValidationSeverity.WARNING}
        
        def get_status(check_codes: List[str]) -> ValidationSeverity:
            """Determine status based on related issue codes."""
            if any(c in error_codes for c in check_codes):
                return ValidationSeverity.ERROR
            if any(c in warning_codes for c in check_codes):
                return ValidationSeverity.WARNING
            if any(c in issue_codes for c in check_codes):
                return ValidationSeverity.INFO
            return ValidationSeverity.PASS
        
        # Data Integrity Checks
        data_integrity = [
            ChecklistItem(
                category="Data Integrity",
                item="Data types are compatible with chart type",
                status=get_status(["LINE_NOMINAL_X", "SCATTER_NON_NUMERIC_X", 
                                   "SCATTER_NON_NUMERIC_Y"]),
                details="All column data types match axis requirements"
            ),
            ChecklistItem(
                category="Data Integrity",
                item="Negative values handled appropriately",
                status=get_status(["PIE_NEGATIVE_VALUES", "SIZE_NEGATIVE_VALUES", 
                                   "LOG_SCALE_NEGATIVE"]),
                details="Chart type can represent all values in data"
            ),
            ChecklistItem(
                category="Data Integrity",
                item="Category count is manageable",
                status=get_status(["PIE_TOO_MANY_SLICES", "HIGH_CARDINALITY_BAR", 
                                   "TOO_MANY_COLORS"]),
                details="Number of categories does not exceed chart capacity"
            ),
        ]
        
        # Axis Integrity Checks
        axis_integrity = [
            ChecklistItem(
                category="Axis Integrity",
                item="Y-axis starts at zero (where required)",
                status=get_status(["BAR_TRUNCATED_AXIS", "TRUNCATED_AXIS_BAR", 
                                   "AREA_ZERO_BASELINE"]),
                details="Bar and area charts use zero baseline"
            ),
            ChecklistItem(
                category="Axis Integrity",
                item="Axis scales are appropriate",
                status=get_status(["LOG_SCALE_NEGATIVE", "LOG_SCALE_ZERO", 
                                   "LOG_SCALE_USED", "TRUNCATED_AXIS_DECLARED"]),
                details="Linear or log scale is appropriate for data"
            ),
            ChecklistItem(
                category="Axis Integrity",
                item="Dual axes avoided or justified",
                status=get_status(["DUAL_AXIS_USED"]),
                details="Single axis or clear justification for dual axes"
            ),
            ChecklistItem(
                category="Axis Integrity",
                item="Aspect ratio appropriate",
                status=get_status(["EXTREME_ASPECT_RATIO"]),
                details="Chart dimensions do not distort perception"
            ),
        ]
        
        # Encoding Validity Checks
        encoding_validity = [
            ChecklistItem(
                category="Encoding Validity",
                item="Color encoding used appropriately",
                status=get_status(["TOO_MANY_COLORS"]),
                details="Color categories are distinguishable"
            ),
            ChecklistItem(
                category="Encoding Validity",
                item="Size encoding used appropriately",
                status=get_status(["SIZE_NON_NUMERIC", "SIZE_NEGATIVE_VALUES", 
                                   "SIZE_PERCEPTION"]),
                details="Size encodes numeric non-negative values"
            ),
        ]
        
        # Accessibility Checks
        accessibility = [
            ChecklistItem(
                category="Accessibility",
                item="Colorblind-safe palette used",
                status=get_status(["COLORBLIND_REQUIRED", "COLOR_ONLY_ENCODING"]),
                details="Colors are distinguishable for colorblind users"
            ),
            ChecklistItem(
                category="Accessibility",
                item="Screen reader support provided",
                status=get_status(["SCREEN_READER_REQUIRED"]),
                details="Alt text and ARIA labels are included"
            ),
        ]
        
        # Interpretability Checks
        interpretability = [
            ChecklistItem(
                category="Interpretability",
                item="Chart type matches analytical intent",
                status=get_status(["INTENT_CHART_MISMATCH", "INTENT_WEAK_MATCH"]),
                details=f"Chart type supports '{intent.value}' effectively"
            ),
            ChecklistItem(
                category="Interpretability",
                item="Chart type is not inherently misleading",
                status=get_status(["PIE_CHART_ACCURACY", "STACKED_BAR_COMPARISON"]),
                details="Selected chart type has acceptable perceptual accuracy"
            ),
            ChecklistItem(
                category="Interpretability",
                item="Data is properly aggregated for visualization",
                status=get_status(["LARGE_DATA_AGGREGATION"]),
                details="Large datasets are appropriately summarized"
            ),
        ]
        
        return ValidationChecklist(
            data_integrity=data_integrity,
            axis_integrity=axis_integrity,
            encoding_validity=encoding_validity,
            accessibility=accessibility,
            interpretability=interpretability
        )
    
    def _build_data_integrity_rules(self) -> Dict:
        """Build data integrity validation rules."""
        return {
            "require_numeric_for_scatter": True,
            "require_ordered_for_line": True,
            "max_pie_slices": 7,
            "max_bar_categories": 30,
        }
    
    def _build_axis_rules(self) -> Dict:
        """Build axis validation rules."""
        return {
            "bar_zero_baseline": True,
            "area_zero_baseline": True,
            "warn_dual_axis": True,
            "warn_log_scale": True,
        }
    
    def _build_encoding_rules(self) -> Dict:
        """Build encoding validation rules."""
        return {
            "max_color_categories": 10,
            "size_numeric_only": True,
            "size_non_negative": True,
        }
