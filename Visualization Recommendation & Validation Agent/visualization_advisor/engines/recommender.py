"""
Visualization Recommendation Engine

Core logic for recommending appropriate chart types based on 
data types and analytical intent.

This module implements the mapping rules and scoring algorithms
without any visualization rendering.
"""

from typing import Dict, List, Optional, Tuple
import logging

from visualization_advisor.schemas import (
    VisualizationRequest,
    ColumnInfo,
    ChartRecommendation,
    EncodingRecommendation,
    AntiPattern,
    DataType,
    AnalyticalIntent,
    ChartType,
    EncodingChannel,
    ValidationSeverity,
    INTENT_CHART_MAPPING,
    DATA_TYPE_ENCODINGS,
)
from visualization_advisor.core.logging import AgentLogger


class RecommendationEngine:
    """
    Engine for producing chart type recommendations.
    
    Uses a rule-based approach combining:
    1. Data type compatibility
    2. Analytical intent alignment
    3. Perceptual effectiveness rankings
    4. Best practice constraints
    """
    
    def __init__(self, logger: Optional[AgentLogger] = None):
        """Initialize the recommendation engine."""
        self.logger = logger
        
        # Additional mappings for data type requirements
        self._chart_data_requirements = self._build_chart_requirements()
        
        # Chart descriptions for rationale
        self._chart_descriptions = self._build_chart_descriptions()
    
    def recommend(
        self,
        request: VisualizationRequest
    ) -> Tuple[List[ChartRecommendation], List[AntiPattern]]:
        """
        Generate chart recommendations based on the request.
        
        Args:
            request: VisualizationRequest with columns and intent
            
        Returns:
            Tuple of (recommendations, anti_patterns)
        """
        intent = request.intent
        columns = request.columns
        config = request.config
        
        if self.logger:
            self.logger.debug(
                f"Generating recommendations",
                intent=intent.value,
                column_count=len(columns)
            )
        
        # Get candidate charts from intent mapping
        intent_charts = INTENT_CHART_MAPPING.get(intent, {})
        
        # Score each candidate
        scored_charts: List[Tuple[ChartType, float, Dict]] = []
        
        for chart_type, base_score in intent_charts.items():
            # Apply filters and adjustments
            is_valid, adjustments, context = self._evaluate_chart(
                chart_type, columns, intent, config
            )
            
            if is_valid:
                final_score = base_score + adjustments
                scored_charts.append((chart_type, final_score, context))
        
        # Sort by score descending
        scored_charts.sort(key=lambda x: x[1], reverse=True)
        
        # Build recommendations
        recommendations = []
        for rank, (chart_type, score, context) in enumerate(
            scored_charts[:config.max_recommendations], start=1
        ):
            rec = self._build_recommendation(
                rank=rank,
                chart_type=chart_type,
                score=score,
                columns=columns,
                intent=intent,
                context=context,
                config=config
            )
            recommendations.append(rec)
        
        # Build anti-patterns
        anti_patterns = self._identify_anti_patterns(columns, intent, config)
        
        if self.logger:
            self.logger.debug(
                f"Generated {len(recommendations)} recommendations, "
                f"{len(anti_patterns)} anti-patterns"
            )
        
        return recommendations, anti_patterns
    
    def _evaluate_chart(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent,
        config
    ) -> Tuple[bool, float, Dict]:
        """
        Evaluate if a chart type is valid for the given columns and intent.
        
        Returns:
            Tuple of (is_valid, score_adjustment, context_dict)
        """
        adjustments = 0.0
        context = {}
        
        # Check configuration exclusions
        if not config.allow_pie_charts and chart_type in [ChartType.PIE, ChartType.DONUT]:
            return False, 0.0, {}
        
        # Get requirements for this chart type
        requirements = self._chart_data_requirements.get(chart_type, {})
        
        # Check minimum column requirements
        min_cols = requirements.get("min_columns", 1)
        max_cols = requirements.get("max_columns", 10)
        
        if len(columns) < min_cols or len(columns) > max_cols:
            return False, 0.0, {}
        
        # Check required data types
        required_types = requirements.get("required_types", [])
        column_types = {col.data_type for col in columns}
        
        for req_type_set in required_types:
            if not column_types.intersection(set(req_type_set)):
                return False, 0.0, {}
        
        # Check for recommended types (bonus points)
        recommended_types = requirements.get("recommended_types", [])
        if recommended_types:
            for rec_type_set in recommended_types:
                if column_types.intersection(set(rec_type_set)):
                    adjustments += 1.0
        
        # Check cardinality constraints
        max_categories = requirements.get("max_categories")
        if max_categories:
            for col in columns:
                if col.data_type in [DataType.NOMINAL, DataType.ORDINAL]:
                    if col.unique_count > max_categories:
                        adjustments -= 2.0
                        context['high_cardinality_warning'] = True
        
        # Prefer simpler charts if configured
        if config.prefer_simplicity:
            complexity = requirements.get("complexity", 1)
            adjustments -= (complexity - 1) * 0.5
        
        # Check data size recommendations
        for col in columns:
            if col.total_count > 10000:
                # Large datasets: prefer aggregated views
                if chart_type in [ChartType.SCATTER, ChartType.STRIP]:
                    adjustments -= 1.0
                    context['large_dataset_warning'] = True
        
        return True, adjustments, context
    
    def _build_recommendation(
        self,
        rank: int,
        chart_type: ChartType,
        score: float,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent,
        context: Dict,
        config
    ) -> ChartRecommendation:
        """Build a complete recommendation object."""
        
        # Calculate confidence (normalize score to 0-1)
        max_possible_score = 12.0  # Approximate max
        confidence = min(1.0, max(0.0, score / max_possible_score))
        
        # Get encodings
        encodings = self._recommend_encodings(chart_type, columns, intent)
        
        # Build rationale
        rationale = self._build_rationale(chart_type, columns, intent)
        
        # Get strengths and limitations
        strengths = self._get_chart_strengths(chart_type, columns, intent)
        limitations = self._get_chart_limitations(chart_type, columns, context)
        
        # Get implementation guidance
        guidance = self._get_implementation_guidance(chart_type, columns, intent)
        
        return ChartRecommendation(
            rank=rank,
            chart_type=chart_type,
            confidence=round(confidence, 3),
            encodings=encodings,
            rationale=rationale,
            strengths=strengths,
            limitations=limitations,
            guidance=guidance
        )
    
    def _recommend_encodings(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[EncodingRecommendation]:
        """Recommend visual encodings for each column."""
        encodings = []
        
        # Get typical encoding patterns for this chart type
        patterns = self._get_encoding_patterns(chart_type)
        
        # Categorize columns by type
        numeric_cols = [c for c in columns if c.data_type in 
                       [DataType.CONTINUOUS, DataType.DISCRETE]]
        categorical_cols = [c for c in columns if c.data_type in 
                          [DataType.NOMINAL, DataType.ORDINAL, DataType.BINARY]]
        temporal_cols = [c for c in columns if c.data_type == DataType.TEMPORAL]
        
        # Assign primary encodings based on chart and intent
        if chart_type in [ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL]:
            if categorical_cols and numeric_cols:
                encodings.append(EncodingRecommendation(
                    column=categorical_cols[0].name,
                    channel=EncodingChannel.POSITION_X if chart_type == ChartType.BAR_VERTICAL 
                            else EncodingChannel.POSITION_Y,
                    justification="Categories on axis for comparison"
                ))
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[0].name,
                    channel=EncodingChannel.LENGTH,
                    justification="Bar length encodes quantity accurately"
                ))
        
        elif chart_type == ChartType.LINE:
            if temporal_cols and numeric_cols:
                encodings.append(EncodingRecommendation(
                    column=temporal_cols[0].name,
                    channel=EncodingChannel.POSITION_X,
                    justification="Time flows left-to-right by convention"
                ))
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[0].name,
                    channel=EncodingChannel.POSITION_Y,
                    justification="Vertical position for continuous values"
                ))
        
        elif chart_type == ChartType.SCATTER:
            if len(numeric_cols) >= 2:
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[0].name,
                    channel=EncodingChannel.POSITION_X,
                    justification="Independent variable on X-axis"
                ))
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[1].name,
                    channel=EncodingChannel.POSITION_Y,
                    justification="Dependent variable on Y-axis"
                ))
                if len(numeric_cols) >= 3:
                    encodings.append(EncodingRecommendation(
                        column=numeric_cols[2].name,
                        channel=EncodingChannel.SIZE,
                        justification="Third dimension via point size"
                    ))
                if categorical_cols:
                    encodings.append(EncodingRecommendation(
                        column=categorical_cols[0].name,
                        channel=EncodingChannel.COLOR_HUE,
                        justification="Categories distinguished by color"
                    ))
        
        elif chart_type in [ChartType.HISTOGRAM, ChartType.BOX_PLOT, ChartType.VIOLIN]:
            if numeric_cols:
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[0].name,
                    channel=EncodingChannel.POSITION_X,
                    justification="Distribution shown along X-axis"
                ))
        
        elif chart_type == ChartType.HEATMAP:
            if len(categorical_cols) >= 2 and numeric_cols:
                encodings.append(EncodingRecommendation(
                    column=categorical_cols[0].name,
                    channel=EncodingChannel.POSITION_X,
                    justification="First categorical dimension"
                ))
                encodings.append(EncodingRecommendation(
                    column=categorical_cols[1].name,
                    channel=EncodingChannel.POSITION_Y,
                    justification="Second categorical dimension"
                ))
                encodings.append(EncodingRecommendation(
                    column=numeric_cols[0].name,
                    channel=EncodingChannel.COLOR_SATURATION,
                    justification="Color intensity encodes value"
                ))
        
        return encodings
    
    def _get_encoding_patterns(self, chart_type: ChartType) -> Dict:
        """Get typical encoding patterns for a chart type."""
        patterns = {
            ChartType.BAR_VERTICAL: {"x": "categorical", "y": "numeric"},
            ChartType.BAR_HORIZONTAL: {"x": "numeric", "y": "categorical"},
            ChartType.LINE: {"x": "temporal", "y": "numeric"},
            ChartType.SCATTER: {"x": "numeric", "y": "numeric"},
            ChartType.HISTOGRAM: {"x": "numeric"},
            ChartType.BOX_PLOT: {"y": "numeric", "x": "categorical"},
            ChartType.HEATMAP: {"x": "categorical", "y": "categorical", "color": "numeric"},
        }
        return patterns.get(chart_type, {})
    
    def _build_rationale(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> str:
        """Build human-readable rationale for the recommendation."""
        
        desc = self._chart_descriptions.get(chart_type, "")
        
        # Map intent to description
        intent_desc = {
            AnalyticalIntent.COMPARE_VALUES: "comparing values across categories",
            AnalyticalIntent.SHOW_TREND: "showing trends over time",
            AnalyticalIntent.SHOW_DISTRIBUTION: "visualizing data distribution",
            AnalyticalIntent.SHOW_CORRELATION: "exploring relationships between variables",
            AnalyticalIntent.COMPARE_DISTRIBUTIONS: "comparing distributions across groups",
            AnalyticalIntent.SHOW_COMPOSITION: "showing parts of a whole",
            AnalyticalIntent.SHOW_RANKING: "displaying ranked values",
            AnalyticalIntent.COMPARE_PROPORTIONS: "comparing proportions",
        }
        
        intent_text = intent_desc.get(intent, f"the intent '{intent.value}'")
        
        return f"{desc} This chart type is well-suited for {intent_text}."
    
    def _get_chart_strengths(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[str]:
        """Get list of strengths for a chart type."""
        
        strengths_map = {
            ChartType.BAR_HORIZONTAL: [
                "Allows easy reading of long category labels",
                "Natural for comparing values across categories",
                "Precise value comparison via bar length"
            ],
            ChartType.BAR_VERTICAL: [
                "Familiar and widely understood",
                "Good for moderate number of categories",
                "Clear value comparison"
            ],
            ChartType.LINE: [
                "Shows continuity and trends effectively",
                "Multiple series can be compared",
                "Connects data points to emphasize change"
            ],
            ChartType.SCATTER: [
                "Reveals correlation and clustering",
                "Shows individual data points",
                "Can encode up to 4 dimensions (x, y, size, color)"
            ],
            ChartType.HISTOGRAM: [
                "Shows distribution shape clearly",
                "Reveals modality (peaks)",
                "Indicates spread and central tendency"
            ],
            ChartType.BOX_PLOT: [
                "Summarizes distribution with key statistics",
                "Highlights outliers",
                "Excellent for group comparisons"
            ],
            ChartType.HEATMAP: [
                "Compact representation of matrix data",
                "Reveals patterns across two dimensions",
                "Scalable to many categories"
            ],
            ChartType.LOLLIPOP: [
                "Less visual clutter than bars",
                "Clear value reading",
                "Modern and clean appearance"
            ],
        }
        
        return strengths_map.get(chart_type, ["Appropriate for stated intent"])
    
    def _get_chart_limitations(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        context: Dict
    ) -> List[str]:
        """Get list of limitations for a chart type."""
        
        limitations = []
        
        # Add context-specific warnings
        if context.get('high_cardinality_warning'):
            limitations.append("Many categories may create visual clutter")
        
        if context.get('large_dataset_warning'):
            limitations.append("Large dataset may cause overplotting or performance issues")
        
        # Chart-specific limitations
        chart_limits = {
            ChartType.PIE: [
                "Difficult to compare slice sizes accurately",
                "Limited to ~5-7 categories for readability",
                "Does not show actual values"
            ],
            ChartType.SCATTER: [
                "May have overplotting with many points",
                "Requires understanding of correlation interpretation"
            ],
            ChartType.BAR_STACKED: [
                "Only bottom segment has common baseline",
                "Hard to compare middle segments across bars"
            ],
            ChartType.RADAR: [
                "Area distorts with many axes",
                "Order of axes affects perception",
                "Not suitable for precise comparisons"
            ],
            ChartType.AREA: [
                "Filled area can be misleading",
                "Baseline must start at zero"
            ],
        }
        
        limitations.extend(chart_limits.get(chart_type, []))
        
        return limitations if limitations else ["No significant limitations for this use case"]
    
    def _get_implementation_guidance(
        self,
        chart_type: ChartType,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent
    ) -> List[str]:
        """Get implementation tips for the chart type."""
        
        guidance = []
        
        # Universal guidance
        guidance.append("Ensure clear axis labels with units")
        guidance.append("Provide a descriptive title that states the insight")
        
        # Chart-specific guidance
        if chart_type in [ChartType.BAR_VERTICAL, ChartType.BAR_HORIZONTAL]:
            guidance.append("Start Y-axis at zero for accurate comparison")
            guidance.append("Sort bars by value unless order is inherently meaningful")
            
            # Check for potential baseline issue
            for col in columns:
                if col.has_negative:
                    guidance.append("Include both positive and negative axis range")
        
        elif chart_type == ChartType.LINE:
            guidance.append("Ensure time axis is uniformly spaced")
            guidance.append("Consider whether to start Y-axis at zero based on context")
            guidance.append("Limit to 5-7 lines for readability")
        
        elif chart_type == ChartType.SCATTER:
            guidance.append("Add trend line if showing correlation")
            guidance.append("Use transparency for many points")
            guidance.append("Consider hexbin or density plot for very large datasets")
        
        elif chart_type == ChartType.HISTOGRAM:
            guidance.append("Choose bin width carefully - too many bins add noise")
            guidance.append("Consider using density plot for comparing multiple distributions")
        
        elif chart_type == ChartType.HEATMAP:
            guidance.append("Use a colorblind-safe sequential color palette")
            guidance.append("Consider adding value annotations in cells")
        
        return guidance
    
    def _identify_anti_patterns(
        self,
        columns: List[ColumnInfo],
        intent: AnalyticalIntent,
        config
    ) -> List[AntiPattern]:
        """Identify chart types that should be avoided."""
        
        anti_patterns = []
        
        # Always warn about pie charts
        if intent != AnalyticalIntent.COMPARE_PROPORTIONS:
            anti_patterns.append(AntiPattern(
                chart_type=ChartType.PIE,
                reason="Pie charts make value comparison difficult and are not suited for this intent",
                severity=ValidationSeverity.WARNING
            ))
        
        # Warn about pie with many categories
        for col in columns:
            if col.data_type in [DataType.NOMINAL, DataType.ORDINAL]:
                if col.unique_count > 5:
                    if intent == AnalyticalIntent.COMPARE_PROPORTIONS:
                        anti_patterns.append(AntiPattern(
                            chart_type=ChartType.PIE,
                            reason=f"Too many categories ({col.unique_count}) for accurate pie chart perception",
                            severity=ValidationSeverity.ERROR
                        ))
        
        # Warn about line charts for non-temporal data
        has_temporal = any(c.data_type == DataType.TEMPORAL for c in columns)
        if not has_temporal and intent == AnalyticalIntent.COMPARE_VALUES:
            anti_patterns.append(AntiPattern(
                chart_type=ChartType.LINE,
                reason="Line charts imply continuity and should be used for temporal or sequential data",
                severity=ValidationSeverity.WARNING
            ))
        
        # Warn about radar charts
        anti_patterns.append(AntiPattern(
            chart_type=ChartType.RADAR,
            reason="Radar charts distort perception due to area scaling and axis ordering effects",
            severity=ValidationSeverity.WARNING
        ))
        
        # Warn about 3D charts (if that were an option)
        # This enforces the config.allow_3d = False default
        
        return anti_patterns
    
    def _build_chart_requirements(self) -> Dict[ChartType, Dict]:
        """Build data requirements for each chart type."""
        return {
            ChartType.BAR_VERTICAL: {
                "min_columns": 2,
                "max_columns": 4,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "recommended_types": [[DataType.CONTINUOUS, DataType.DISCRETE]],
                "max_categories": 20,
                "complexity": 1
            },
            ChartType.BAR_HORIZONTAL: {
                "min_columns": 2,
                "max_columns": 4,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "recommended_types": [[DataType.CONTINUOUS, DataType.DISCRETE]],
                "max_categories": 30,  # More space for labels
                "complexity": 1
            },
            ChartType.BAR_GROUPED: {
                "min_columns": 3,
                "max_columns": 4,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "max_categories": 10,
                "complexity": 2
            },
            ChartType.BAR_STACKED: {
                "min_columns": 3,
                "max_columns": 4,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "max_categories": 10,
                "complexity": 2
            },
            ChartType.LINE: {
                "min_columns": 2,
                "max_columns": 6,
                "required_types": [[DataType.TEMPORAL, DataType.ORDINAL]],
                "recommended_types": [[DataType.CONTINUOUS]],
                "complexity": 1
            },
            ChartType.SCATTER: {
                "min_columns": 2,
                "max_columns": 5,
                "required_types": [[DataType.CONTINUOUS, DataType.DISCRETE]],
                "complexity": 1
            },
            ChartType.HISTOGRAM: {
                "min_columns": 1,
                "max_columns": 2,
                "required_types": [[DataType.CONTINUOUS, DataType.DISCRETE]],
                "complexity": 1
            },
            ChartType.BOX_PLOT: {
                "min_columns": 1,
                "max_columns": 3,
                "required_types": [[DataType.CONTINUOUS, DataType.DISCRETE]],
                "max_categories": 10,
                "complexity": 2
            },
            ChartType.VIOLIN: {
                "min_columns": 1,
                "max_columns": 3,
                "required_types": [[DataType.CONTINUOUS]],
                "max_categories": 10,
                "complexity": 2
            },
            ChartType.HEATMAP: {
                "min_columns": 3,
                "max_columns": 3,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "complexity": 2
            },
            ChartType.PIE: {
                "min_columns": 2,
                "max_columns": 2,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "max_categories": 5,
                "complexity": 1
            },
            ChartType.TREEMAP: {
                "min_columns": 2,
                "max_columns": 4,
                "required_types": [[DataType.NOMINAL]],
                "complexity": 2
            },
            ChartType.LOLLIPOP: {
                "min_columns": 2,
                "max_columns": 3,
                "required_types": [[DataType.NOMINAL, DataType.ORDINAL]],
                "max_categories": 20,
                "complexity": 1
            },
            ChartType.SLOPE: {
                "min_columns": 3,
                "max_columns": 4,
                "complexity": 2
            },
            ChartType.CHOROPLETH: {
                "min_columns": 2,
                "max_columns": 3,
                "required_types": [[DataType.GEOGRAPHIC]],
                "complexity": 3
            },
        }
    
    def _build_chart_descriptions(self) -> Dict[ChartType, str]:
        """Build human-readable descriptions for chart types."""
        return {
            ChartType.BAR_VERTICAL: "Vertical bar chart uses bar height to represent values.",
            ChartType.BAR_HORIZONTAL: "Horizontal bar chart is ideal when category labels are long.",
            ChartType.BAR_GROUPED: "Grouped bar chart shows multiple values per category side-by-side.",
            ChartType.BAR_STACKED: "Stacked bar chart shows composition within categories.",
            ChartType.LINE: "Line chart connects data points to show trends and patterns over time.",
            ChartType.SCATTER: "Scatter plot shows relationships between two continuous variables.",
            ChartType.HISTOGRAM: "Histogram shows the distribution of a single continuous variable.",
            ChartType.BOX_PLOT: "Box plot summarizes distribution with quartiles and outliers.",
            ChartType.VIOLIN: "Violin plot combines box plot with kernel density estimation.",
            ChartType.HEATMAP: "Heatmap uses color intensity to show values across a matrix.",
            ChartType.PIE: "Pie chart shows proportions of a whole.",
            ChartType.TREEMAP: "Treemap uses nested rectangles to show hierarchical proportions.",
            ChartType.LOLLIPOP: "Lollipop chart is a cleaner alternative to bar charts.",
            ChartType.SLOPE: "Slope chart shows change between two time points.",
            ChartType.CHOROPLETH: "Choropleth map uses color to show values across geographic regions.",
        }
