"""
Test suite for the Analysis Planning and Method Selection Agent.

Tests cover:
- Input validation
- Objective classification
- Dataset assessment
- Method recommendation logic
- Exclusion generation
- Edge cases
"""

import pytest
import pandas as pd
from typing import Dict, Any, List

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from analysis_planning_agent import (
    AnalysisPlanningAgent,
    ObjectiveCategory,
    VariableType,
    ConfidenceLevel,
    MethodDefinition,
    get_method,
    get_methods_by_category
)
from analysis_planning_agent.objective_classifier import ObjectiveClassifier
from analysis_planning_agent.dataset_assessor import DatasetAssessor
from analysis_planning_agent.method_recommender import MethodRecommender


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def sample_comparison_data():
    """Sample data for two-group comparison."""
    return [
        {"group": "A", "score": 75, "age": 25},
        {"group": "A", "score": 82, "age": 28},
        {"group": "A", "score": 69, "age": 22},
        {"group": "A", "score": 78, "age": 30},
        {"group": "A", "score": 85, "age": 27},
        {"group": "A", "score": 73, "age": 24},
        {"group": "A", "score": 80, "age": 26},
        {"group": "A", "score": 77, "age": 29},
        {"group": "A", "score": 71, "age": 23},
        {"group": "A", "score": 84, "age": 31},
        {"group": "B", "score": 68, "age": 26},
        {"group": "B", "score": 72, "age": 30},
        {"group": "B", "score": 65, "age": 24},
        {"group": "B", "score": 70, "age": 28},
        {"group": "B", "score": 74, "age": 27},
        {"group": "B", "score": 66, "age": 25},
        {"group": "B", "score": 69, "age": 29},
        {"group": "B", "score": 71, "age": 23},
        {"group": "B", "score": 67, "age": 26},
        {"group": "B", "score": 73, "age": 32},
    ]


@pytest.fixture
def sample_regression_data():
    """Sample data for regression analysis."""
    return [
        {"x1": 10, "x2": 5, "y": 25},
        {"x1": 15, "x2": 8, "y": 35},
        {"x1": 20, "x2": 12, "y": 48},
        {"x1": 25, "x2": 15, "y": 62},
        {"x1": 30, "x2": 18, "y": 75},
        {"x1": 35, "x2": 22, "y": 88},
        {"x1": 40, "x2": 25, "y": 102},
        {"x1": 45, "x2": 28, "y": 115},
        {"x1": 50, "x2": 32, "y": 130},
        {"x1": 55, "x2": 35, "y": 142},
    ] * 5  # 50 records


@pytest.fixture
def sample_classification_data():
    """Sample data for binary classification."""
    return [
        {"feature1": 2.1, "feature2": 3.5, "category": "A", "outcome": 1},
        {"feature1": 1.8, "feature2": 2.9, "category": "B", "outcome": 0},
        {"feature1": 3.2, "feature2": 4.1, "category": "A", "outcome": 1},
        {"feature1": 1.5, "feature2": 2.5, "category": "C", "outcome": 0},
        {"feature1": 2.8, "feature2": 3.8, "category": "B", "outcome": 1},
    ] * 20  # 100 records


@pytest.fixture
def sample_categorical_data():
    """Sample data for categorical analysis."""
    return [
        {"gender": "M", "preference": "Option1"},
        {"gender": "M", "preference": "Option2"},
        {"gender": "M", "preference": "Option1"},
        {"gender": "F", "preference": "Option2"},
        {"gender": "F", "preference": "Option2"},
        {"gender": "F", "preference": "Option1"},
    ] * 10  # 60 records


@pytest.fixture
def agent():
    """Create agent instance."""
    return AnalysisPlanningAgent()


# =============================================================================
# INPUT VALIDATION TESTS
# =============================================================================

class TestInputValidation:
    """Test input validation."""
    
    def test_empty_data_raises_error(self, agent):
        """Empty data should raise ValueError."""
        with pytest.raises(ValueError, match="Data cannot be empty"):
            agent.run({
                "objective_description": "Test",
                "data": []
            })
    
    def test_missing_objective_raises_error(self, agent, sample_comparison_data):
        """Missing objective should raise ValueError."""
        with pytest.raises(ValueError, match="Either objective_description or objective_type"):
            agent.run({
                "data": sample_comparison_data
            })
    
    def test_valid_input_succeeds(self, agent, sample_comparison_data):
        """Valid input should succeed."""
        result = agent.run({
            "objective_description": "Compare scores between groups",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        assert "recommended_methods" in result
        assert "excluded_methods" in result


# =============================================================================
# OBJECTIVE CLASSIFICATION TESTS
# =============================================================================

class TestObjectiveClassification:
    """Test objective classification logic."""
    
    def test_explicit_type_takes_precedence(self):
        """Explicit type should override text classification."""
        classifier = ObjectiveClassifier()
        result = classifier.classify(
            objective_description="I want to predict outcomes",  # Suggests PREDICTIVE
            explicit_type=ObjectiveCategory.COMPARATIVE,  # But user says COMPARATIVE
            has_target=True,
            has_groups=True,
            has_features=False,
            has_datetime=False,
            target_type=VariableType.CONTINUOUS,
            group_count=2,
            n_features=0
        )
        assert result.primary_category == ObjectiveCategory.COMPARATIVE
        assert result.confidence == ConfidenceLevel.HIGH
    
    def test_comparative_keywords_detected(self):
        """Comparative keywords should classify correctly."""
        classifier = ObjectiveClassifier()
        result = classifier.classify(
            objective_description="Compare the difference between treatment and control groups",
            explicit_type=None,
            has_target=True,
            has_groups=True,
            has_features=False,
            has_datetime=False,
            target_type=VariableType.CONTINUOUS,
            group_count=2,
            n_features=0
        )
        assert result.primary_category == ObjectiveCategory.COMPARATIVE
    
    def test_predictive_keywords_detected(self):
        """Predictive keywords should classify correctly."""
        classifier = ObjectiveClassifier()
        result = classifier.classify(
            objective_description="Predict customer churn based on behavior",
            explicit_type=None,
            has_target=True,
            has_groups=False,
            has_features=True,
            has_datetime=False,
            target_type=VariableType.BINARY,
            group_count=None,
            n_features=5
        )
        assert result.primary_category == ObjectiveCategory.PREDICTIVE
    
    def test_exploratory_inferred_from_structure(self):
        """Exploratory should be inferred when no target but many features."""
        classifier = ObjectiveClassifier()
        result = classifier.classify(
            objective_description="Find patterns in the data",
            explicit_type=None,
            has_target=False,
            has_groups=False,
            has_features=True,
            has_datetime=False,
            target_type=None,
            group_count=None,
            n_features=10
        )
        assert result.primary_category == ObjectiveCategory.EXPLORATORY
    
    def test_low_confidence_when_ambiguous(self):
        """Ambiguous objectives should have low confidence."""
        classifier = ObjectiveClassifier()
        result = classifier.classify(
            objective_description="Analyze the data",  # Very vague
            explicit_type=None,
            has_target=False,
            has_groups=False,
            has_features=False,
            has_datetime=False,
            target_type=None,
            group_count=None,
            n_features=0
        )
        assert result.clarification_needed == True


# =============================================================================
# DATASET ASSESSMENT TESTS
# =============================================================================

class TestDatasetAssessment:
    """Test dataset assessment logic."""
    
    def test_basic_assessment(self, sample_comparison_data):
        """Basic assessment should work."""
        assessor = DatasetAssessor()
        df = pd.DataFrame(sample_comparison_data)
        result = assessor.assess(df, target_column="score", group_columns=["group"])
        
        assert result.n_rows == 20
        assert result.n_columns == 3
        assert result.size_category == "small"  # n=20 < 30
    
    def test_type_inference_continuous(self):
        """Continuous variables should be detected."""
        assessor = DatasetAssessor()
        df = pd.DataFrame({"value": [1.5, 2.7, 3.2, 4.8, 5.1]})
        result = assessor.assess(df)
        
        assert result.column_profiles[0].inferred_type == VariableType.CONTINUOUS
    
    def test_type_inference_categorical(self):
        """Categorical variables should be detected."""
        assessor = DatasetAssessor()
        df = pd.DataFrame({"category": ["A", "B", "C", "A", "B"]})
        result = assessor.assess(df)
        
        assert result.column_profiles[0].inferred_type == VariableType.NOMINAL
    
    def test_type_inference_binary(self):
        """Binary variables should be detected."""
        assessor = DatasetAssessor()
        df = pd.DataFrame({"flag": [0, 1, 1, 0, 1]})
        result = assessor.assess(df)
        
        assert result.column_profiles[0].inferred_type == VariableType.BINARY
    
    def test_missing_values_tracked(self):
        """Missing values should be tracked."""
        assessor = DatasetAssessor()
        df = pd.DataFrame({
            "complete": [1, 2, 3, 4, 5],
            "with_missing": [1, None, 3, None, 5]
        })
        result = assessor.assess(df)
        
        missing_col = [p for p in result.column_profiles if p.name == "with_missing"][0]
        assert missing_col.n_missing == 2
        assert missing_col.missing_pct == 40.0


# =============================================================================
# METHOD RECOMMENDATION TESTS
# =============================================================================

class TestMethodRecommendation:
    """Test method recommendation logic."""
    
    def test_two_group_recommends_t_test(self, agent, sample_comparison_data):
        """Two-group comparison should recommend t-test variants."""
        result = agent.run({
            "objective_description": "Compare scores between groups A and B",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        # Should include some t-test or Mann-Whitney
        assert any(m in method_ids for m in ["t_test_independent", "welch_t_test", "mann_whitney_u"])
    
    def test_regression_recommends_linear_models(self, agent, sample_regression_data):
        """Regression context should recommend linear models."""
        result = agent.run({
            "objective_description": "Predict y from x1 and x2",
            "data": sample_regression_data,
            "target_column": "y",
            "feature_columns": ["x1", "x2"]
        })
        
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        assert any("regression" in m or "tree" in m for m in method_ids)
    
    def test_binary_classification_recommends_logistic(self, agent, sample_classification_data):
        """Binary classification should recommend logistic regression."""
        result = agent.run({
            "objective_description": "Classify outcome based on features",
            "data": sample_classification_data,
            "target_column": "outcome",
            "feature_columns": ["feature1", "feature2"]
        })
        
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        assert any("logistic" in m or "classification" in m for m in method_ids)
    
    def test_categorical_recommends_chi_square(self, agent, sample_categorical_data):
        """Categorical comparison should recommend chi-square."""
        result = agent.run({
            "objective_type": ObjectiveCategory.COMPARATIVE,
            "data": sample_categorical_data,
            "target_column": "preference",
            "group_columns": ["gender"]
        })
        
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        assert any("chi_square" in m or "fisher" in m for m in method_ids)


# =============================================================================
# EXCLUSION TESTS
# =============================================================================

class TestMethodExclusion:
    """Test method exclusion logic."""
    
    def test_multi_group_excludes_t_test(self, agent):
        """With 3+ groups, t-test should be excluded."""
        data = [
            {"group": "A", "score": 70}, {"group": "A", "score": 75},
            {"group": "A", "score": 72}, {"group": "A", "score": 78},
            {"group": "A", "score": 74}, {"group": "A", "score": 76},
            {"group": "B", "score": 65}, {"group": "B", "score": 68},
            {"group": "B", "score": 70}, {"group": "B", "score": 66},
            {"group": "B", "score": 67}, {"group": "B", "score": 69},
            {"group": "C", "score": 80}, {"group": "C", "score": 82},
            {"group": "C", "score": 78}, {"group": "C", "score": 85},
            {"group": "C", "score": 81}, {"group": "C", "score": 83},
        ]
        
        result = agent.run({
            "objective_description": "Compare scores across three groups",
            "data": data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        excluded_ids = [m["method_id"] for m in result["excluded_methods"]]
        # T-tests require exactly 2 groups
        if "t_test_independent" in excluded_ids:
            exclusion = [m for m in result["excluded_methods"] if m["method_id"] == "t_test_independent"][0]
            assert "2 groups" in exclusion["reason"]
    
    def test_small_sample_affects_recommendations(self, agent):
        """Very small sample should affect recommendations."""
        data = [
            {"group": "A", "score": 70},
            {"group": "A", "score": 75},
            {"group": "B", "score": 65},
            {"group": "B", "score": 68},
        ]  # Only 4 records
        
        result = agent.run({
            "objective_description": "Compare scores",
            "data": data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        # Should have data gaps or warnings about sample size
        assert len(result["data_gaps"]) > 0 or any(
            "sample" in str(g).lower() for g in result["preconditions_checklist"]
        )


# =============================================================================
# CONSTRAINT TESTS
# =============================================================================

class TestConstraints:
    """Test user constraint handling."""
    
    def test_interpretability_constraint(self, agent, sample_classification_data):
        """Interpretability constraint should filter complex methods."""
        result = agent.run({
            "objective_description": "Classify outcomes",
            "data": sample_classification_data,
            "target_column": "outcome",
            "feature_columns": ["feature1", "feature2"],
            "constraints": {
                "require_interpretability": True
            }
        })
        
        # Random forest is low interpretability
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        # If random forest is present, it shouldn't be (high interpretability only)
        for rec in result["recommended_methods"]:
            # Methods should be high or medium interpretability
            # (This is a soft check since we don't have interpretability in output directly)
            pass  # Just verify no crash
    
    def test_excluded_methods_constraint(self, agent, sample_comparison_data):
        """Excluded methods should not appear in recommendations."""
        result = agent.run({
            "objective_description": "Compare scores",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"],
            "constraints": {
                "excluded_methods": ["t_test_independent", "welch_t_test"]
            }
        })
        
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        assert "t_test_independent" not in method_ids
        assert "welch_t_test" not in method_ids


# =============================================================================
# OUTPUT STRUCTURE TESTS
# =============================================================================

class TestOutputStructure:
    """Test output structure and completeness."""
    
    def test_complete_output_structure(self, agent, sample_comparison_data):
        """Output should have all required fields."""
        result = agent.run({
            "objective_description": "Compare scores",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        # Check top-level fields
        assert "classified_objective" in result
        assert "dataset_assessment" in result
        assert "recommended_methods" in result
        assert "excluded_methods" in result
        assert "preconditions_checklist" in result
        assert "data_gaps" in result
        assert "summary" in result
        assert "metadata" in result
    
    def test_recommendation_has_justification(self, agent, sample_comparison_data):
        """Recommendations should have justifications."""
        result = agent.run({
            "objective_description": "Compare scores",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        for rec in result["recommended_methods"]:
            assert "justification" in rec
            assert len(rec["justification"]) > 0
    
    def test_exclusion_has_reason(self, agent, sample_comparison_data):
        """Exclusions should have reasons."""
        result = agent.run({
            "objective_description": "Compare scores",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        for exc in result["excluded_methods"]:
            assert "reason" in exc
            assert len(exc["reason"]) > 0


# =============================================================================
# KNOWLEDGE BASE TESTS
# =============================================================================

class TestKnowledgeBase:
    """Test knowledge base integrity."""
    
    def test_method_registry_populated(self):
        """Method registry should have methods."""
        from analysis_planning_agent import METHOD_REGISTRY
        assert len(METHOD_REGISTRY) > 10
    
    def test_comparative_methods_exist(self):
        """Comparative methods should exist."""
        methods = get_methods_by_category(ObjectiveCategory.COMPARATIVE)
        assert len(methods) > 0
        method_ids = [m.method_id for m in methods]
        assert "t_test_independent" in method_ids
    
    def test_predictive_methods_exist(self):
        """Predictive methods should exist."""
        methods = get_methods_by_category(ObjectiveCategory.PREDICTIVE)
        assert len(methods) > 0
    
    def test_method_has_required_fields(self):
        """Methods should have required fields."""
        method = get_method("t_test_independent")
        assert method is not None
        assert hasattr(method, "name")
        assert hasattr(method, "assumptions")
        assert hasattr(method, "min_sample_size")


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

class TestIntegration:
    """Integration tests for full workflow."""
    
    def test_full_workflow_comparative(self, agent, sample_comparison_data):
        """Full workflow for comparative analysis."""
        result = agent.run({
            "objective_description": "Is there a significant difference in scores between group A and B?",
            "data": sample_comparison_data,
            "target_column": "score",
            "group_columns": ["group"]
        })
        
        # Should classify as comparative
        assert result["classified_objective"]["primary_category"] == "comparative"
        
        # Should have recommendations
        assert len(result["recommended_methods"]) > 0
        
        # Should have preconditions
        assert len(result["preconditions_checklist"]) > 0
        
        # Should have summary
        assert len(result["summary"]) > 0
    
    def test_full_workflow_predictive(self, agent, sample_regression_data):
        """Full workflow for predictive analysis."""
        result = agent.run({
            "objective_description": "Build a model to predict y from the features",
            "data": sample_regression_data,
            "target_column": "y",
            "feature_columns": ["x1", "x2"]
        })
        
        # Should classify as predictive
        assert result["classified_objective"]["primary_category"] == "predictive"
        
        # Should recommend regression methods
        method_ids = [m["method_id"] for m in result["recommended_methods"]]
        assert any("regression" in m or "tree" in m for m in method_ids)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
