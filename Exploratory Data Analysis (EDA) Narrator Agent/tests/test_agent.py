"""
Tests for EDA Narrator Agent

Comprehensive test suite ensuring deterministic, correct behavior.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime
import json

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from eda_narrator import (
    EDANarratorAgent,
    EDARequest,
    EDAConfig,
    EDAResult,
    CorrelationMethod,
    NormalityTest,
)
from eda_narrator.exceptions import (
    EDANarratorError,
    ValidationError,
    DataLoadError,
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def sample_numeric_df():
    """Create a simple numeric DataFrame for testing."""
    np.random.seed(42)
    n = 100
    return pd.DataFrame({
        "normal": np.random.normal(0, 1, n),
        "uniform": np.random.uniform(0, 10, n),
        "exponential": np.random.exponential(2, n),
    })


@pytest.fixture
def sample_mixed_df():
    """Create a mixed-type DataFrame for testing."""
    np.random.seed(42)
    n = 100
    return pd.DataFrame({
        "numeric1": np.random.normal(50, 10, n),
        "numeric2": np.random.uniform(0, 100, n),
        "category": np.random.choice(["A", "B", "C"], n),
        "boolean": np.random.choice([True, False], n),
    })


@pytest.fixture
def sample_with_missing():
    """Create a DataFrame with missing values."""
    np.random.seed(42)
    n = 100
    df = pd.DataFrame({
        "col1": np.random.normal(0, 1, n),
        "col2": np.random.normal(0, 1, n),
    })
    df.loc[0:9, "col1"] = np.nan  # 10% missing
    df.loc[0:24, "col2"] = np.nan  # 25% missing
    return df


@pytest.fixture
def correlated_df():
    """Create a DataFrame with known correlations."""
    np.random.seed(42)
    n = 100
    x = np.random.normal(0, 1, n)
    return pd.DataFrame({
        "x": x,
        "y_positive": x * 2 + np.random.normal(0, 0.1, n),  # Strong positive
        "y_negative": -x * 2 + np.random.normal(0, 0.1, n),  # Strong negative
        "y_uncorrelated": np.random.normal(0, 1, n),  # No correlation
    })


@pytest.fixture
def agent():
    """Create an EDA agent for testing."""
    return EDANarratorAgent(verbose=False)


# =============================================================================
# Agent Initialization Tests
# =============================================================================

class TestAgentInitialization:
    """Tests for agent initialization."""
    
    def test_default_initialization(self):
        """Test agent initializes with defaults."""
        agent = EDANarratorAgent()
        assert agent is not None
        assert agent.logger is not None
    
    def test_verbose_initialization(self):
        """Test agent initializes with verbose mode."""
        agent = EDANarratorAgent(verbose=True)
        assert agent is not None
    
    def test_json_logging_initialization(self):
        """Test agent initializes with JSON logging."""
        agent = EDANarratorAgent(json_logging=True)
        assert agent is not None


# =============================================================================
# Request Validation Tests
# =============================================================================

class TestRequestValidation:
    """Tests for request validation."""
    
    def test_valid_dataframe_request(self, sample_numeric_df):
        """Test valid DataFrame request is accepted."""
        request = EDARequest(data_frame=sample_numeric_df)
        assert request.data_frame is not None
    
    def test_missing_data_source_raises(self):
        """Test that missing data source raises error."""
        with pytest.raises(ValueError):
            EDARequest()
    
    def test_config_defaults(self):
        """Test default configuration values."""
        config = EDAConfig()
        assert config.compute_descriptive is True
        assert config.compute_distribution is True
        assert config.compute_correlation is True
        assert config.correlation_method == CorrelationMethod.PEARSON


# =============================================================================
# Descriptive Statistics Tests
# =============================================================================

class TestDescriptiveStatistics:
    """Tests for descriptive statistics computation."""
    
    def test_basic_stats_computed(self, agent, sample_numeric_df):
        """Test basic statistics are computed."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_distribution=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        assert result.descriptive_report is not None
        assert result.descriptive_report.total_rows == 100
        assert result.descriptive_report.numeric_column_count == 3
    
    def test_numeric_stats_properties(self, agent, sample_numeric_df):
        """Test numeric column statistics have all required properties."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_distribution=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        for stats in result.descriptive_report.numeric_stats:
            assert stats.column is not None
            assert stats.count > 0
            assert stats.mean is not None
            assert stats.median is not None
            assert stats.std is not None
            assert stats.min is not None
            assert stats.max is not None
    
    def test_missing_values_detected(self, agent, sample_with_missing):
        """Test missing values are correctly detected."""
        request = EDARequest(
            data_frame=sample_with_missing,
            config=EDAConfig(
                compute_distribution=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        col1_stats = next(
            s for s in result.descriptive_report.numeric_stats 
            if s.column == "col1"
        )
        col2_stats = next(
            s for s in result.descriptive_report.numeric_stats 
            if s.column == "col2"
        )
        
        assert col1_stats.missing_percentage == 10.0
        assert col2_stats.missing_percentage == 25.0


# =============================================================================
# Distribution Analysis Tests
# =============================================================================

class TestDistributionAnalysis:
    """Tests for distribution diagnostics."""
    
    def test_normality_test_performed(self, agent, sample_numeric_df):
        """Test normality test is performed."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        assert result.distribution_report is not None
        assert result.distribution_report.columns_analyzed == 3
    
    def test_skewness_computed(self, agent, sample_numeric_df):
        """Test skewness is computed for each column."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        for diag in result.distribution_report.diagnostics:
            assert diag.skewness is not None
            assert diag.skewness_category is not None
    
    def test_kurtosis_computed(self, agent, sample_numeric_df):
        """Test kurtosis is computed for each column."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_correlation=False
            )
        )
        result = agent.analyze(request)
        
        for diag in result.distribution_report.diagnostics:
            assert diag.kurtosis is not None
            assert diag.kurtosis_category is not None


# =============================================================================
# Correlation Analysis Tests
# =============================================================================

class TestCorrelationAnalysis:
    """Tests for correlation analysis."""
    
    def test_correlation_matrix_computed(self, agent, correlated_df):
        """Test correlation matrix is computed."""
        request = EDARequest(
            data_frame=correlated_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_distribution=False
            )
        )
        result = agent.analyze(request)
        
        assert result.correlation_report is not None
        assert result.correlation_report.columns_analyzed == 4
        assert len(result.correlation_report.correlation_matrix) == 4
    
    def test_strong_correlations_detected(self, agent, correlated_df):
        """Test strong correlations are detected."""
        request = EDARequest(
            data_frame=correlated_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_distribution=False,
                correlation_threshold_strong=0.9
            )
        )
        result = agent.analyze(request)
        
        # Should detect x ↔ y_positive and x ↔ y_negative
        assert len(result.correlation_report.strong_correlations) >= 2
    
    def test_correlation_direction(self, agent, correlated_df):
        """Test correlation direction is correctly identified."""
        request = EDARequest(
            data_frame=correlated_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_distribution=False,
                correlation_threshold_strong=0.9
            )
        )
        result = agent.analyze(request)
        
        # Find the x ↔ y_positive correlation
        positive_pair = next(
            (p for p in result.correlation_report.strong_correlations
             if p.column_2 == "y_positive" or p.column_1 == "y_positive"),
            None
        )
        assert positive_pair is not None
        assert positive_pair.direction == "positive"
        
        # Find the x ↔ y_negative correlation
        negative_pair = next(
            (p for p in result.correlation_report.strong_correlations
             if p.column_2 == "y_negative" or p.column_1 == "y_negative"),
            None
        )
        assert negative_pair is not None
        assert negative_pair.direction == "negative"


# =============================================================================
# Summary Generation Tests
# =============================================================================

class TestSummaryGeneration:
    """Tests for analytical summary generation."""
    
    def test_summary_has_facts(self, agent, sample_numeric_df):
        """Test summary contains observed facts."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        assert result.summary is not None
        assert len(result.summary.observed_facts) > 0
    
    def test_facts_reference_statistics(self, agent, sample_numeric_df):
        """Test each fact references a statistic."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        for fact in result.summary.observed_facts:
            assert fact.statistic_reference is not None
            assert fact.statistic_value is not None
    
    def test_summary_has_key_findings(self, agent, sample_numeric_df):
        """Test summary contains key findings."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        assert len(result.summary.key_findings) > 0
    
    def test_summary_has_limitations(self, agent, sample_numeric_df):
        """Test summary contains limitations."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        assert len(result.summary.limitations) > 0


# =============================================================================
# Reproducibility Tests
# =============================================================================

class TestReproducibility:
    """Tests for determinism and reproducibility."""
    
    def test_same_input_same_output(self, agent, sample_numeric_df):
        """Test same input produces same statistical results."""
        request = EDARequest(data_frame=sample_numeric_df.copy())
        
        result1 = agent.analyze(request)
        result2 = agent.analyze(request)
        
        # Compare statistical outputs (not timestamps)
        for s1, s2 in zip(
            result1.descriptive_report.numeric_stats,
            result2.descriptive_report.numeric_stats
        ):
            assert s1.mean == s2.mean
            assert s1.std == s2.std
    
    def test_data_hash_computed(self, agent, sample_numeric_df):
        """Test data hash is computed for reproducibility."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        assert result.metadata.data_hash is not None
        assert len(result.metadata.data_hash) == 64  # SHA256 hex
    
    def test_metadata_contains_versions(self, agent, sample_numeric_df):
        """Test metadata contains version information."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        assert result.metadata.agent_version is not None
        assert result.metadata.python_version is not None
        assert result.metadata.pandas_version is not None
        assert result.metadata.numpy_version is not None
        assert result.metadata.scipy_version is not None


# =============================================================================
# Serialization Tests
# =============================================================================

class TestSerialization:
    """Tests for JSON serialization."""
    
    def test_to_json(self, agent, sample_numeric_df):
        """Test result serializes to JSON."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        json_str = result.to_json()
        assert json_str is not None
        
        # Verify it's valid JSON
        parsed = json.loads(json_str)
        assert "metadata" in parsed
        assert "summary" in parsed
    
    def test_to_dict(self, agent, sample_numeric_df):
        """Test result converts to dictionary."""
        request = EDARequest(data_frame=sample_numeric_df)
        result = agent.analyze(request)
        
        result_dict = result.to_dict()
        assert isinstance(result_dict, dict)
        assert "metadata" in result_dict


# =============================================================================
# Configuration Tests
# =============================================================================

class TestConfiguration:
    """Tests for configuration options."""
    
    def test_skip_descriptive(self, agent, sample_numeric_df):
        """Test skipping descriptive statistics."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(compute_descriptive=False)
        )
        result = agent.analyze(request)
        
        assert result.descriptive_report is None
        assert "descriptive_statistics" in result.analyses_skipped
    
    def test_skip_distribution(self, agent, sample_numeric_df):
        """Test skipping distribution analysis."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(compute_distribution=False)
        )
        result = agent.analyze(request)
        
        assert result.distribution_report is None
        assert "distribution_diagnostics" in result.analyses_skipped
    
    def test_skip_correlation(self, agent, sample_numeric_df):
        """Test skipping correlation analysis."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(compute_correlation=False)
        )
        result = agent.analyze(request)
        
        assert result.correlation_report is None
        assert "correlation_analysis" in result.analyses_skipped
    
    def test_spearman_correlation(self, agent, sample_numeric_df):
        """Test Spearman correlation method."""
        request = EDARequest(
            data_frame=sample_numeric_df,
            config=EDAConfig(
                compute_descriptive=False,
                compute_distribution=False,
                correlation_method=CorrelationMethod.SPEARMAN
            )
        )
        result = agent.analyze(request)
        
        assert result.correlation_report.method == CorrelationMethod.SPEARMAN


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
