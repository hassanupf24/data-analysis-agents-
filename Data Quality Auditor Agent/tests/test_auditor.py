"""
Unit tests for the Data Quality Auditor Agent.

These tests verify correctness across all audit modules.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime

from data_quality_auditor import (
    DataQualityAuditorAgent,
    AuditRequest,
    AuditConfig,
)
from data_quality_auditor.schemas import OutlierMethod, DataTypeCategory
from data_quality_auditor.auditors import (
    SchemaAuditor,
    MissingAuditor,
    DuplicateAuditor,
    TypeConsistencyAuditor,
    OutlierAuditor,
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def sample_df():
    """Create a sample DataFrame for testing."""
    np.random.seed(42)
    return pd.DataFrame({
        "id": range(1, 101),
        "name": [f"Person_{i}" for i in range(1, 101)],
        "age": np.random.randint(18, 80, 100),
        "salary": np.random.normal(50000, 10000, 100),
        "category": np.random.choice(["A", "B", "C"], 100),
    })


@pytest.fixture
def df_with_missing():
    """Create a DataFrame with missing values."""
    return pd.DataFrame({
        "a": [1, 2, None, 4, 5],
        "b": ["x", None, "z", None, "v"],
        "c": [1.0, 2.0, 3.0, 4.0, 5.0],  # No missing
    })


@pytest.fixture
def df_with_duplicates():
    """Create a DataFrame with duplicate rows."""
    df = pd.DataFrame({
        "a": [1, 2, 3, 1, 2],
        "b": ["x", "y", "z", "x", "y"],
    })
    return df


@pytest.fixture
def df_with_mixed_types():
    """Create a DataFrame with mixed types in a column."""
    return pd.DataFrame({
        "mixed": [1, "two", 3, "four", 5],
        "consistent": [1, 2, 3, 4, 5],
    })


@pytest.fixture
def df_with_outliers():
    """Create a DataFrame with clear outliers."""
    return pd.DataFrame({
        "normal": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20],
        "with_outlier": [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 1000],
    })


# =============================================================================
# Schema Auditor Tests
# =============================================================================

class TestSchemaAuditor:
    """Tests for schema inspection."""
    
    def test_basic_schema(self, sample_df):
        """Test basic schema detection."""
        auditor = SchemaAuditor()
        report = auditor.audit(sample_df, AuditConfig())
        
        assert report.row_count == 100
        assert report.column_count == 5
        assert len(report.columns) == 5
    
    def test_column_types(self, sample_df):
        """Test column type detection."""
        auditor = SchemaAuditor()
        report = auditor.audit(sample_df, AuditConfig())
        
        # Check specific columns
        id_col = next(c for c in report.columns if c.name == "id")
        assert id_col.inferred_category == DataTypeCategory.NUMERIC
        
        name_col = next(c for c in report.columns if c.name == "name")
        assert name_col.inferred_category == DataTypeCategory.STRING
    
    def test_empty_dataframe(self):
        """Test handling of empty DataFrame."""
        auditor = SchemaAuditor()
        df = pd.DataFrame(columns=["a", "b", "c"])
        report = auditor.audit(df, AuditConfig())
        
        assert report.row_count == 0
        assert report.column_count == 3


# =============================================================================
# Missing Values Auditor Tests
# =============================================================================

class TestMissingAuditor:
    """Tests for missing value detection."""
    
    def test_missing_detection(self, df_with_missing):
        """Test basic missing value detection."""
        auditor = MissingAuditor()
        report = auditor.audit(df_with_missing, AuditConfig())
        
        assert report.total_missing == 3  # 1 in 'a', 2 in 'b'
        assert report.columns_with_missing == 2
    
    def test_missing_percentage(self, df_with_missing):
        """Test missing percentage calculation."""
        auditor = MissingAuditor()
        report = auditor.audit(df_with_missing, AuditConfig())
        
        col_a = next(c for c in report.column_details if c.column == "a")
        assert col_a.missing_percentage == 20.0  # 1/5
    
    def test_no_missing(self, sample_df):
        """Test DataFrame with no missing values."""
        auditor = MissingAuditor()
        report = auditor.audit(sample_df, AuditConfig())
        
        assert report.total_missing == 0
        assert report.columns_with_missing == 0
    
    def test_empty_string_as_missing(self):
        """Test treating empty strings as missing."""
        df = pd.DataFrame({"a": ["x", "", "z", "", "v"]})
        auditor = MissingAuditor()
        
        config = AuditConfig(treat_empty_string_as_missing=True)
        report = auditor.audit(df, config)
        
        assert report.total_missing == 2


# =============================================================================
# Duplicate Auditor Tests
# =============================================================================

class TestDuplicateAuditor:
    """Tests for duplicate detection."""
    
    def test_duplicate_detection(self, df_with_duplicates):
        """Test basic duplicate detection."""
        auditor = DuplicateAuditor()
        report = auditor.audit(df_with_duplicates, AuditConfig())
        
        assert report.duplicate_row_count == 4  # 2 pairs
        assert report.unique_row_count == 1
    
    def test_no_duplicates(self, sample_df):
        """Test DataFrame with no duplicates."""
        auditor = DuplicateAuditor()
        report = auditor.audit(sample_df, AuditConfig())
        
        assert report.duplicate_row_count == 0
    
    def test_duplicate_subset(self):
        """Test duplicate detection with column subset."""
        df = pd.DataFrame({
            "a": [1, 1, 2],
            "b": ["x", "y", "z"],
        })
        auditor = DuplicateAuditor()
        
        # Check duplicates on column 'a' only
        config = AuditConfig(duplicate_subset=["a"])
        report = auditor.audit(df, config)
        
        assert report.duplicate_row_count == 2  # Rows 0 and 1


# =============================================================================
# Type Consistency Auditor Tests
# =============================================================================

class TestTypeConsistencyAuditor:
    """Tests for type consistency checking."""
    
    def test_mixed_type_detection(self, df_with_mixed_types):
        """Test detection of mixed types."""
        auditor = TypeConsistencyAuditor()
        report = auditor.audit(df_with_mixed_types, AuditConfig())
        
        assert report.inconsistent_columns == 1
        
        inconsistency = report.inconsistencies[0]
        assert inconsistency.column == "mixed"
        assert "int" in inconsistency.detected_types
        assert "str" in inconsistency.detected_types
    
    def test_consistent_types(self):
        """Test DataFrame with consistent types."""
        df = pd.DataFrame({
            "a": [1, 2, 3, 4, 5],
            "b": ["x", "y", "z", "a", "b"],
        })
        auditor = TypeConsistencyAuditor()
        report = auditor.audit(df, AuditConfig())
        
        assert report.inconsistent_columns == 0


# =============================================================================
# Outlier Auditor Tests
# =============================================================================

class TestOutlierAuditor:
    """Tests for outlier detection."""
    
    def test_outlier_detection_iqr(self, df_with_outliers):
        """Test outlier detection using IQR method."""
        auditor = OutlierAuditor()
        config = AuditConfig(outlier_method=OutlierMethod.IQR)
        report = auditor.audit(df_with_outliers, config)
        
        outlier_col = next(
            c for c in report.column_details if c.column == "with_outlier"
        )
        assert outlier_col.outlier_count >= 1  # At least the value 1000
    
    def test_outlier_detection_zscore(self, df_with_outliers):
        """Test outlier detection using Z-score method."""
        auditor = OutlierAuditor()
        config = AuditConfig(outlier_method=OutlierMethod.ZSCORE)
        report = auditor.audit(df_with_outliers, config)
        
        outlier_col = next(
            c for c in report.column_details if c.column == "with_outlier"
        )
        assert outlier_col.outlier_count >= 1
    
    def test_outlier_detection_mad(self, df_with_outliers):
        """Test outlier detection using MAD method."""
        auditor = OutlierAuditor()
        config = AuditConfig(outlier_method=OutlierMethod.MAD)
        report = auditor.audit(df_with_outliers, config)
        
        outlier_col = next(
            c for c in report.column_details if c.column == "with_outlier"
        )
        assert outlier_col.outlier_count >= 1
    
    def test_no_outliers(self):
        """Test DataFrame with no outliers."""
        df = pd.DataFrame({"a": range(1, 101)})  # Linear sequence
        auditor = OutlierAuditor()
        report = auditor.audit(df, AuditConfig())
        
        # Uniform distribution should have no IQR outliers
        assert report.total_outliers == 0


# =============================================================================
# Main Agent Tests
# =============================================================================

class TestDataQualityAuditorAgent:
    """Tests for the main agent."""
    
    def test_basic_audit(self, sample_df):
        """Test basic audit flow."""
        agent = DataQualityAuditorAgent()
        
        request = AuditRequest(data_frame=sample_df)
        result = agent.audit(request)
        
        assert result.metadata.audit_id is not None
        assert result.metadata.data_hash is not None
        assert result.summary.overall_quality_score >= 0
    
    def test_all_reports_generated(self, sample_df):
        """Test that all reports are generated when enabled."""
        agent = DataQualityAuditorAgent()
        
        config = AuditConfig(
            check_schema=True,
            check_missing=True,
            check_duplicates=True,
            check_type_consistency=True,
            check_outliers=True,
        )
        
        request = AuditRequest(data_frame=sample_df, config=config)
        result = agent.audit(request)
        
        assert result.schema_report is not None
        assert result.missing_report is not None
        assert result.duplicate_report is not None
        assert result.type_consistency_report is not None
        assert result.outlier_report is not None
    
    def test_selective_checks(self, sample_df):
        """Test that disabled checks return None."""
        agent = DataQualityAuditorAgent()
        
        config = AuditConfig(
            check_schema=True,
            check_missing=False,
            check_duplicates=False,
            check_type_consistency=False,
            check_outliers=False,
        )
        
        request = AuditRequest(data_frame=sample_df, config=config)
        result = agent.audit(request)
        
        assert result.schema_report is not None
        assert result.missing_report is None
        assert result.duplicate_report is None
        assert result.type_consistency_report is None
        assert result.outlier_report is None
    
    def test_json_serialization(self, sample_df):
        """Test that results can be serialized to JSON."""
        agent = DataQualityAuditorAgent()
        
        request = AuditRequest(data_frame=sample_df)
        result = agent.audit(request)
        
        # Should not raise
        json_str = result.to_json()
        assert isinstance(json_str, str)
        assert len(json_str) > 0
    
    def test_deterministic_output(self, sample_df):
        """Test that same input produces same output (except timestamps)."""
        agent = DataQualityAuditorAgent()
        
        request = AuditRequest(data_frame=sample_df)
        result1 = agent.audit(request)
        result2 = agent.audit(request)
        
        # Data hash should be identical
        assert result1.metadata.data_hash == result2.metadata.data_hash
        
        # Quality score should be identical
        assert result1.summary.overall_quality_score == result2.summary.overall_quality_score


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
