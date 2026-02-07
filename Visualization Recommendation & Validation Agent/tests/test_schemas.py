"""
Unit tests for schemas module.

Tests Pydantic schema validation and data type definitions.
"""

import pytest
from visualization_advisor.schemas import (
    DataType,
    AnalyticalIntent,
    ChartType,
    ValidationSeverity,
    EncodingChannel,
    ColumnInfo,
    VisualizationConfig,
    VisualizationRequest,
    VisualizationContext,
    ProposedVisualization,
    ValidationRequest,
    ChartRecommendation,
    ValidationIssue,
    ChecklistItem,
    ValidationChecklist,
    DATA_TYPE_ENCODINGS,
    INTENT_CHART_MAPPING,
)


class TestEnums:
    """Test enum definitions."""
    
    def test_data_type_values(self):
        """Test all data types are defined."""
        assert DataType.CONTINUOUS.value == "continuous"
        assert DataType.DISCRETE.value == "discrete"
        assert DataType.NOMINAL.value == "nominal"
        assert DataType.ORDINAL.value == "ordinal"
        assert DataType.BINARY.value == "binary"
        assert DataType.TEMPORAL.value == "temporal"
        assert DataType.GEOGRAPHIC.value == "geographic"
        assert DataType.IDENTIFIER.value == "identifier"
        assert DataType.TEXT.value == "text"
        assert DataType.UNKNOWN.value == "unknown"
    
    def test_analytical_intent_values(self):
        """Test all intents are defined."""
        assert AnalyticalIntent.COMPARE_VALUES.value == "compare_values"
        assert AnalyticalIntent.SHOW_TREND.value == "show_trend"
        assert AnalyticalIntent.SHOW_CORRELATION.value == "show_correlation"
        assert AnalyticalIntent.SHOW_DISTRIBUTION.value == "show_distribution"
    
    def test_chart_type_values(self):
        """Test key chart types are defined."""
        assert ChartType.BAR_VERTICAL.value == "bar_vertical"
        assert ChartType.BAR_HORIZONTAL.value == "bar_horizontal"
        assert ChartType.LINE.value == "line"
        assert ChartType.SCATTER.value == "scatter"
        assert ChartType.HISTOGRAM.value == "histogram"
        assert ChartType.PIE.value == "pie"
    
    def test_validation_severity_values(self):
        """Test severity levels."""
        assert ValidationSeverity.ERROR.value == "error"
        assert ValidationSeverity.WARNING.value == "warning"
        assert ValidationSeverity.INFO.value == "info"
        assert ValidationSeverity.PASS.value == "pass"


class TestColumnInfo:
    """Test ColumnInfo schema."""
    
    def test_create_basic_column(self):
        """Test creating a basic column info."""
        col = ColumnInfo(
            name="test_column",
            data_type=DataType.CONTINUOUS,
            unique_count=100,
            total_count=1000
        )
        
        assert col.name == "test_column"
        assert col.data_type == DataType.CONTINUOUS
        assert col.unique_count == 100
        assert col.total_count == 1000
        assert col.null_count == 0  # Default
    
    def test_column_with_all_properties(self):
        """Test column with all optional properties."""
        col = ColumnInfo(
            name="sales",
            data_type=DataType.CONTINUOUS,
            unique_count=950,
            total_count=1000,
            null_count=50,
            sample_values=[100.5, 200.3, 150.7],
            min_value=10.0,
            max_value=5000.0,
            has_negative=False,
            is_sorted=True
        )
        
        assert col.null_count == 50
        assert col.min_value == 10.0
        assert col.max_value == 5000.0
        assert col.has_negative is False
        assert col.is_sorted is True
    
    def test_cardinality_property(self):
        """Test cardinality calculation."""
        col = ColumnInfo(
            name="test",
            data_type=DataType.NOMINAL,
            unique_count=50,
            total_count=100
        )
        
        assert col.cardinality == 0.5
    
    def test_is_high_cardinality_by_count(self):
        """Test high cardinality detection by count."""
        col = ColumnInfo(
            name="test",
            data_type=DataType.NOMINAL,
            unique_count=25,
            total_count=1000
        )
        
        assert col.is_high_cardinality is True
    
    def test_is_high_cardinality_by_ratio(self):
        """Test high cardinality detection by ratio."""
        col = ColumnInfo(
            name="test",
            data_type=DataType.NOMINAL,
            unique_count=15,
            total_count=20  # 75% unique
        )
        
        assert col.is_high_cardinality is True
    
    def test_not_high_cardinality(self):
        """Test normal cardinality."""
        col = ColumnInfo(
            name="test",
            data_type=DataType.NOMINAL,
            unique_count=5,
            total_count=1000
        )
        
        assert col.is_high_cardinality is False
    
    def test_categorical_column_with_categories(self):
        """Test categorical column with category list."""
        col = ColumnInfo(
            name="region",
            data_type=DataType.NOMINAL,
            unique_count=4,
            total_count=100,
            categories=["North", "South", "East", "West"]
        )
        
        assert col.categories == ["North", "South", "East", "West"]


class TestVisualizationConfig:
    """Test VisualizationConfig schema."""
    
    def test_default_config(self):
        """Test default configuration values."""
        config = VisualizationConfig()
        
        assert config.max_recommendations == 5
        assert config.strict_validation is True
        assert config.include_rationale is True
        assert config.include_anti_patterns is True
        assert config.prefer_simplicity is True
        assert config.allow_pie_charts is False
        assert config.allow_3d is False
    
    def test_custom_config(self):
        """Test custom configuration."""
        config = VisualizationConfig(
            max_recommendations=3,
            allow_pie_charts=True
        )
        
        assert config.max_recommendations == 3
        assert config.allow_pie_charts is True


class TestVisualizationRequest:
    """Test VisualizationRequest schema."""
    
    def test_create_valid_request(self):
        """Test creating a valid request."""
        columns = [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100
            ),
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=90,
                total_count=100
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        assert len(request.columns) == 2
        assert request.intent == AnalyticalIntent.COMPARE_VALUES
        assert request.config is not None
    
    def test_request_with_context(self):
        """Test request with visualization context."""
        columns = [
            ColumnInfo(
                name="x",
                data_type=DataType.CONTINUOUS,
                unique_count=50,
                total_count=100
            )
        ]
        
        context = VisualizationContext(
            row_count=100,
            column_count=5,
            require_colorblind_safe=True
        )
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.SHOW_DISTRIBUTION,
            context=context
        )
        
        assert request.context.require_colorblind_safe is True
    
    def test_request_empty_columns_fails(self):
        """Test that empty columns list fails validation."""
        with pytest.raises(Exception):
            VisualizationRequest(
                columns=[],
                intent=AnalyticalIntent.COMPARE_VALUES
            )


class TestProposedVisualization:
    """Test ProposedVisualization schema."""
    
    def test_create_basic_proposal(self):
        """Test creating a basic visualization proposal."""
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value"
        )
        
        assert proposed.chart_type == ChartType.BAR_VERTICAL
        assert proposed.x_column == "category"
        assert proposed.y_column == "value"
    
    def test_proposal_with_axis_config(self):
        """Test proposal with axis configuration."""
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value",
            starts_at_zero=False,
            uses_dual_axis=True
        )
        
        assert proposed.starts_at_zero is False
        assert proposed.uses_dual_axis is True


class TestValidationRequest:
    """Test ValidationRequest schema."""
    
    def test_create_validation_request(self):
        """Test creating a validation request."""
        columns = [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100
            ),
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=90,
                total_count=100
            )
        ]
        
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value"
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        assert request.proposed.chart_type == ChartType.BAR_VERTICAL
        assert len(request.columns) == 2
        assert request.intent == AnalyticalIntent.COMPARE_VALUES


class TestMappingTables:
    """Test mapping table definitions."""
    
    def test_data_type_encodings_coverage(self):
        """Test that key data types have encodings defined."""
        assert DataType.CONTINUOUS in DATA_TYPE_ENCODINGS
        assert DataType.NOMINAL in DATA_TYPE_ENCODINGS
        assert DataType.TEMPORAL in DATA_TYPE_ENCODINGS
    
    def test_continuous_encodings(self):
        """Test continuous data type encodings."""
        encodings = DATA_TYPE_ENCODINGS[DataType.CONTINUOUS]
        
        assert EncodingChannel.POSITION_X in encodings
        assert EncodingChannel.POSITION_Y in encodings
        assert EncodingChannel.LENGTH in encodings
    
    def test_nominal_encodings(self):
        """Test nominal data type encodings."""
        encodings = DATA_TYPE_ENCODINGS[DataType.NOMINAL]
        
        assert EncodingChannel.COLOR_HUE in encodings
        assert EncodingChannel.SHAPE in encodings
        # Size should NOT be in nominal encodings
        assert EncodingChannel.SIZE not in encodings
    
    def test_intent_chart_mapping_coverage(self):
        """Test that key intents have chart mappings."""
        assert AnalyticalIntent.COMPARE_VALUES in INTENT_CHART_MAPPING
        assert AnalyticalIntent.SHOW_TREND in INTENT_CHART_MAPPING
        assert AnalyticalIntent.SHOW_CORRELATION in INTENT_CHART_MAPPING
        assert AnalyticalIntent.SHOW_DISTRIBUTION in INTENT_CHART_MAPPING
    
    def test_compare_values_charts(self):
        """Test charts recommended for value comparison."""
        charts = INTENT_CHART_MAPPING[AnalyticalIntent.COMPARE_VALUES]
        
        assert ChartType.BAR_HORIZONTAL in charts
        assert ChartType.BAR_VERTICAL in charts
    
    def test_show_trend_charts(self):
        """Test charts recommended for trends."""
        charts = INTENT_CHART_MAPPING[AnalyticalIntent.SHOW_TREND]
        
        assert ChartType.LINE in charts
    
    def test_show_correlation_charts(self):
        """Test charts recommended for correlation."""
        charts = INTENT_CHART_MAPPING[AnalyticalIntent.SHOW_CORRELATION]
        
        assert ChartType.SCATTER in charts


class TestChartRecommendation:
    """Test ChartRecommendation schema."""
    
    def test_create_recommendation(self):
        """Test creating a chart recommendation."""
        rec = ChartRecommendation(
            rank=1,
            chart_type=ChartType.BAR_HORIZONTAL,
            confidence=0.95,
            rationale="Best for comparing values across categories",
            strengths=["Easy to read labels", "Clear comparison"],
            limitations=["Many categories may clutter"],
            guidance=["Start Y-axis at zero"]
        )
        
        assert rec.rank == 1
        assert rec.chart_type == ChartType.BAR_HORIZONTAL
        assert rec.confidence == 0.95


class TestValidationIssue:
    """Test ValidationIssue schema."""
    
    def test_create_issue(self):
        """Test creating a validation issue."""
        issue = ValidationIssue(
            code="BAR_TRUNCATED_AXIS",
            severity=ValidationSeverity.ERROR,
            message="Bar chart Y-axis should start at zero",
            affected_element="y_axis",
            recommendation="Start axis at zero"
        )
        
        assert issue.code == "BAR_TRUNCATED_AXIS"
        assert issue.severity == ValidationSeverity.ERROR


class TestValidationChecklist:
    """Test ValidationChecklist schema."""
    
    def test_create_checklist(self):
        """Test creating a validation checklist."""
        data_check = ChecklistItem(
            category="Data Integrity",
            item="Data types are compatible",
            status=ValidationSeverity.PASS
        )
        
        axis_check = ChecklistItem(
            category="Axis Integrity",
            item="Y-axis starts at zero",
            status=ValidationSeverity.ERROR,
            details="Bar chart requires zero baseline"
        )
        
        checklist = ValidationChecklist(
            data_integrity=[data_check],
            axis_integrity=[axis_check]
        )
        
        assert checklist.pass_count == 1
        assert checklist.total_count == 2
    
    def test_all_items_property(self):
        """Test all_items aggregation."""
        items = [
            ChecklistItem(
                category="Data Integrity",
                item="Test",
                status=ValidationSeverity.PASS
            )
        ]
        
        checklist = ValidationChecklist(
            data_integrity=items,
            axis_integrity=[],
            encoding_validity=[],
            accessibility=[],
            interpretability=[]
        )
        
        assert len(checklist.all_items) == 1
