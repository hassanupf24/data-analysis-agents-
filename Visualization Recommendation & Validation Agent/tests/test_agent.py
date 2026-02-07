"""
Unit tests for the main VisualizationAdvisorAgent.

Tests recommendation and validation workflows.
"""

import pytest
import pandas as pd
import numpy as np

from visualization_advisor import VisualizationAdvisorAgent
from visualization_advisor.schemas import (
    VisualizationRequest,
    ValidationRequest,
    VisualizationConfig,
    ColumnInfo,
    ProposedVisualization,
    DataType,
    AnalyticalIntent,
    ChartType,
    ValidationSeverity,
)


class TestAgentInitialization:
    """Test agent initialization."""
    
    def test_default_initialization(self):
        """Test agent initializes with defaults."""
        agent = VisualizationAdvisorAgent()
        
        assert agent is not None
        assert agent.recommender is not None
        assert agent.validator is not None
    
    def test_verbose_initialization(self):
        """Test agent initializes with verbose logging."""
        agent = VisualizationAdvisorAgent(verbose=True)
        
        assert agent is not None
    
    def test_json_logging_initialization(self):
        """Test agent initializes with JSON logging."""
        agent = VisualizationAdvisorAgent(json_logging=True)
        
        assert agent is not None


class TestRecommendations:
    """Test recommendation functionality."""
    
    @pytest.fixture
    def agent(self):
        """Create agent fixture."""
        return VisualizationAdvisorAgent()
    
    @pytest.fixture
    def sample_columns(self):
        """Create sample column info."""
        return [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100,
                sample_values=["A", "B", "C", "D", "E"]
            ),
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=95,
                total_count=100,
                min_value=10.0,
                max_value=500.0,
                has_negative=False
            )
        ]
    
    def test_recommend_compare_values(self, agent, sample_columns):
        """Test recommendations for value comparison."""
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.recommend(request)
        
        assert result is not None
        assert len(result.recommendations) > 0
        assert result.recommendations[0].rank == 1
        
        # Bar charts should be recommended for value comparison
        chart_types = [r.chart_type for r in result.recommendations]
        assert ChartType.BAR_HORIZONTAL in chart_types or ChartType.BAR_VERTICAL in chart_types
    
    def test_recommend_show_trend(self, agent):
        """Test recommendations for showing trends."""
        columns = [
            ColumnInfo(
                name="date",
                data_type=DataType.TEMPORAL,
                unique_count=365,
                total_count=365
            ),
            ColumnInfo(
                name="sales",
                data_type=DataType.CONTINUOUS,
                unique_count=350,
                total_count=365,
                min_value=100.0,
                max_value=10000.0
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.SHOW_TREND
        )
        
        result = agent.recommend(request)
        
        assert len(result.recommendations) > 0
        
        # Line chart should be top recommendation for trends
        top_rec = result.recommendations[0]
        assert top_rec.chart_type == ChartType.LINE
    
    def test_recommend_show_correlation(self, agent):
        """Test recommendations for showing correlation."""
        columns = [
            ColumnInfo(
                name="height",
                data_type=DataType.CONTINUOUS,
                unique_count=80,
                total_count=100,
                min_value=150.0,
                max_value=200.0
            ),
            ColumnInfo(
                name="weight",
                data_type=DataType.CONTINUOUS,
                unique_count=85,
                total_count=100,
                min_value=50.0,
                max_value=120.0
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.SHOW_CORRELATION
        )
        
        result = agent.recommend(request)
        
        assert len(result.recommendations) > 0
        
        # Scatter plot should be top recommendation for correlation
        top_rec = result.recommendations[0]
        assert top_rec.chart_type == ChartType.SCATTER
    
    def test_recommend_show_distribution(self, agent):
        """Test recommendations for showing distribution."""
        columns = [
            ColumnInfo(
                name="age",
                data_type=DataType.CONTINUOUS,
                unique_count=70,
                total_count=1000,
                min_value=18.0,
                max_value=85.0
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.SHOW_DISTRIBUTION
        )
        
        result = agent.recommend(request)
        
        assert len(result.recommendations) > 0
        
        # Histogram should be in recommendations for distribution
        chart_types = [r.chart_type for r in result.recommendations]
        assert ChartType.HISTOGRAM in chart_types
    
    def test_recommend_with_config(self, agent, sample_columns):
        """Test recommendations with custom config."""
        config = VisualizationConfig(
            max_recommendations=2,
            allow_pie_charts=True
        )
        
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES,
            config=config
        )
        
        result = agent.recommend(request)
        
        assert len(result.recommendations) <= 2
    
    def test_recommend_includes_anti_patterns(self, agent, sample_columns):
        """Test that anti-patterns are included."""
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.recommend(request)
        
        # Should have anti-patterns listed
        assert len(result.anti_patterns) > 0
    
    def test_recommend_includes_metadata(self, agent, sample_columns):
        """Test that metadata is included in results."""
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES,
            request_id="test-123"
        )
        
        result = agent.recommend(request)
        
        assert result.request_id == "test-123"
        assert "agent_version" in result.metadata
        assert "timestamp_utc" in result.metadata
    
    def test_recommendation_has_rationale(self, agent, sample_columns):
        """Test that recommendations include rationale."""
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.recommend(request)
        
        top_rec = result.recommendations[0]
        assert top_rec.rationale is not None
        assert len(top_rec.rationale) > 0
    
    def test_recommendation_has_encodings(self, agent, sample_columns):
        """Test that recommendations include encoding suggestions."""
        request = VisualizationRequest(
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.recommend(request)
        
        top_rec = result.recommendations[0]
        assert len(top_rec.encodings) > 0


class TestValidation:
    """Test validation functionality."""
    
    @pytest.fixture
    def agent(self):
        """Create agent fixture."""
        return VisualizationAdvisorAgent()
    
    @pytest.fixture
    def sample_columns(self):
        """Create sample column info."""
        return [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100
            ),
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=95,
                total_count=100,
                has_negative=False
            )
        ]
    
    def test_validate_valid_bar_chart(self, agent, sample_columns):
        """Test validation of a valid bar chart."""
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value",
            starts_at_zero=True
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.validate(request)
        
        assert result.is_valid is True
    
    def test_validate_truncated_bar_chart(self, agent, sample_columns):
        """Test validation catches truncated axis in bar chart."""
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value",
            starts_at_zero=False  # This should trigger error
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.validate(request)
        
        # Should fail validation
        assert result.is_valid is False
        assert result.overall_severity == ValidationSeverity.ERROR
        
        # Should have specific issue
        issue_codes = [i.code for i in result.issues]
        assert "BAR_TRUNCATED_AXIS" in issue_codes
    
    def test_validate_pie_chart_many_slices(self, agent):
        """Test validation warns about too many pie slices."""
        columns = [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=12,  # Too many for pie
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
            chart_type=ChartType.PIE,
            x_column="category",
            y_column="value"
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=columns,
            intent=AnalyticalIntent.COMPARE_PROPORTIONS
        )
        
        result = agent.validate(request)
        
        # Should have warning about too many slices
        issue_codes = [i.code for i in result.issues]
        assert "PIE_TOO_MANY_SLICES" in issue_codes
    
    def test_validate_dual_axis_warning(self, agent, sample_columns):
        """Test validation warns about dual axes."""
        proposed = ProposedVisualization(
            chart_type=ChartType.LINE,
            x_column="category",
            y_column="value",
            uses_dual_axis=True
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=sample_columns,
            intent=AnalyticalIntent.SHOW_TREND
        )
        
        result = agent.validate(request)
        
        issue_codes = [i.code for i in result.issues]
        assert "DUAL_AXIS_USED" in issue_codes
    
    def test_validate_includes_checklist(self, agent, sample_columns):
        """Test validation includes checklist."""
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="value"
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=sample_columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result = agent.validate(request)
        
        assert result.checklist is not None
        assert len(result.checklist.data_integrity) > 0
        assert len(result.checklist.axis_integrity) > 0


class TestDataFrameIntegration:
    """Test DataFrame integration methods."""
    
    @pytest.fixture
    def agent(self):
        """Create agent fixture."""
        return VisualizationAdvisorAgent()
    
    @pytest.fixture
    def sample_df(self):
        """Create sample DataFrame."""
        np.random.seed(42)
        return pd.DataFrame({
            "region": np.random.choice(["North", "South", "East", "West"], 100),
            "sales": np.random.uniform(100, 10000, 100),
            "date": pd.date_range("2023-01-01", periods=100)
        })
    
    def test_recommend_from_dataframe(self, agent, sample_df):
        """Test recommendation from DataFrame."""
        result = agent.recommend_from_dataframe(
            df=sample_df,
            columns=["region", "sales"],
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        assert result is not None
        assert len(result.recommendations) > 0
    
    def test_recommend_from_dataframe_all_columns(self, agent, sample_df):
        """Test recommendation using all DataFrame columns."""
        result = agent.recommend_from_dataframe(
            df=sample_df,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        assert result is not None
    
    def test_validate_chart_from_dataframe(self, agent, sample_df):
        """Test chart validation from DataFrame."""
        result = agent.validate_chart(
            chart_type=ChartType.BAR_HORIZONTAL,
            df=sample_df,
            x_column="region",
            y_column="sales",
            intent=AnalyticalIntent.COMPARE_VALUES,
            starts_at_zero=True
        )
        
        assert result is not None
        assert result.is_valid is True
    
    def test_validate_chart_with_truncated_axis(self, agent, sample_df):
        """Test validating chart with truncated axis."""
        result = agent.validate_chart(
            chart_type=ChartType.BAR_HORIZONTAL,
            df=sample_df,
            x_column="region",
            y_column="sales",
            intent=AnalyticalIntent.COMPARE_VALUES,
            starts_at_zero=False
        )
        
        assert result.is_valid is False


class TestStaticMethods:
    """Test static utility methods."""
    
    def test_infer_column_type_numeric(self):
        """Test column type inference for numeric data."""
        series = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], name="test")
        
        col_info = VisualizationAdvisorAgent.infer_column_type(series)
        
        assert col_info.name == "test"
        assert col_info.data_type in [DataType.CONTINUOUS, DataType.DISCRETE]
    
    def test_infer_column_type_categorical(self):
        """Test column type inference for categorical data."""
        series = pd.Series(["A", "B", "C", "A", "B"], name="category")
        
        col_info = VisualizationAdvisorAgent.infer_column_type(series)
        
        assert col_info.data_type == DataType.NOMINAL
    
    def test_get_valid_charts_for_intent(self):
        """Test getting valid charts for an intent."""
        charts = VisualizationAdvisorAgent.get_valid_charts_for_intent(
            AnalyticalIntent.COMPARE_VALUES
        )
        
        assert len(charts) > 0
        assert ChartType.BAR_HORIZONTAL in charts or ChartType.BAR_VERTICAL in charts
    
    def test_get_encoding_recommendations(self):
        """Test getting encoding recommendations for data type."""
        from visualization_advisor.schemas import EncodingChannel
        
        encodings = VisualizationAdvisorAgent.get_encoding_recommendations(
            DataType.CONTINUOUS
        )
        
        assert len(encodings) > 0
        assert EncodingChannel.POSITION_X in encodings


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    @pytest.fixture
    def agent(self):
        """Create agent fixture."""
        return VisualizationAdvisorAgent()
    
    def test_empty_dataframe(self, agent):
        """Test handling of empty DataFrame."""
        df = pd.DataFrame({"a": [], "b": []})
        
        with pytest.raises(Exception):
            agent.recommend_from_dataframe(
                df=df,
                intent=AnalyticalIntent.COMPARE_VALUES
            )
    
    def test_single_column(self, agent):
        """Test recommendation with single column."""
        columns = [
            ColumnInfo(
                name="value",
                data_type=DataType.CONTINUOUS,
                unique_count=95,
                total_count=100
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.SHOW_DISTRIBUTION
        )
        
        result = agent.recommend(request)
        
        assert len(result.recommendations) > 0
    
    def test_validation_missing_column_reference(self, agent):
        """Test validation fails when referenced column doesn't exist."""
        columns = [
            ColumnInfo(
                name="category",
                data_type=DataType.NOMINAL,
                unique_count=5,
                total_count=100
            )
        ]
        
        proposed = ProposedVisualization(
            chart_type=ChartType.BAR_VERTICAL,
            x_column="category",
            y_column="nonexistent"  # This column doesn't exist
        )
        
        request = ValidationRequest(
            proposed=proposed,
            columns=columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        with pytest.raises(Exception):
            agent.validate(request)


class TestDeterminism:
    """Test deterministic behavior."""
    
    def test_same_input_same_output(self):
        """Test that same input produces same output."""
        agent = VisualizationAdvisorAgent()
        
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
                unique_count=95,
                total_count=100
            )
        ]
        
        request = VisualizationRequest(
            columns=columns,
            intent=AnalyticalIntent.COMPARE_VALUES
        )
        
        result1 = agent.recommend(request)
        result2 = agent.recommend(request)
        
        # Chart types should be same
        types1 = [r.chart_type for r in result1.recommendations]
        types2 = [r.chart_type for r in result2.recommendations]
        
        assert types1 == types2
        
        # Confidence scores should be same
        conf1 = [r.confidence for r in result1.recommendations]
        conf2 = [r.confidence for r in result2.recommendations]
        
        assert conf1 == conf2
