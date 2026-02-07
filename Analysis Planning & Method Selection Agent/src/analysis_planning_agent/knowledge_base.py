"""
Knowledge Base for the Analysis Planning Agent.

Contains the method registry with prerequisites, assumptions, and decision rules.
This is a deterministic rule-based system with no ML or LLM components.
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

from .schemas import ObjectiveCategory, VariableType


# =============================================================================
# METHOD DEFINITION DATA STRUCTURE
# =============================================================================

@dataclass
class MethodDefinition:
    """
    Complete definition of an analytical method.
    
    This structure captures all the information needed to evaluate
    whether a method is appropriate for a given analysis.
    """
    method_id: str
    name: str
    category: ObjectiveCategory
    description: str
    
    # Variable requirements
    requires_target: bool = True
    target_types: Set[VariableType] = field(default_factory=set)
    requires_features: bool = False
    feature_types: Set[VariableType] = field(default_factory=set)
    min_features: int = 0
    max_features: Optional[int] = None
    requires_groups: bool = False
    group_count: Optional[int] = None  # None = any, 2 = exactly 2, etc.
    requires_datetime: bool = False
    
    # Sample size requirements
    min_sample_size: int = 10
    recommended_sample_size: int = 30
    min_per_group: int = 5
    recommended_per_group: int = 20
    
    # Statistical assumptions
    assumptions: List[str] = field(default_factory=list)
    parametric: bool = True
    
    # Characteristics
    interpretability: str = "high"  # high, medium, low
    complexity: str = "low"  # low, medium, high
    robustness_to_outliers: str = "low"  # low, medium, high
    robustness_to_missing: str = "low"  # low, medium, high
    
    # Relationships
    alternatives: List[str] = field(default_factory=list)
    contraindications: List[str] = field(default_factory=list)
    
    # Guidance
    strengths: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    interpretation_template: str = ""


# =============================================================================
# METHOD REGISTRY
# =============================================================================

METHOD_REGISTRY: Dict[str, MethodDefinition] = {}


def register_method(method: MethodDefinition) -> None:
    """Register a method in the global registry."""
    METHOD_REGISTRY[method.method_id] = method


# -----------------------------------------------------------------------------
# COMPARATIVE METHODS
# -----------------------------------------------------------------------------

register_method(MethodDefinition(
    method_id="t_test_independent",
    name="Independent Samples T-Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Compare means of a continuous variable between two independent groups.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_groups=True,
    group_count=2,
    min_sample_size=10,
    recommended_sample_size=30,
    min_per_group=5,
    recommended_per_group=20,
    assumptions=[
        "Normality of the dependent variable in each group",
        "Homogeneity of variance (equal variances across groups)",
        "Independence of observations",
        "Continuous dependent variable"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="low",
    alternatives=["welch_t_test", "mann_whitney_u"],
    contraindications=[
        "Severe non-normality without large sample size",
        "Heterogeneous variances",
        "Ordinal data",
        "Paired/matched samples"
    ],
    strengths=[
        "Well-understood and widely accepted",
        "Exact p-values available",
        "Easy to interpret",
        "Good power under normality"
    ],
    limitations=[
        "Sensitive to outliers",
        "Assumes normality (though robust with n>30)",
        "Requires equal variances (use Welch's if not)"
    ],
    interpretation_template="A significant result (p < α) indicates the population means differ between groups."
))

register_method(MethodDefinition(
    method_id="welch_t_test",
    name="Welch's T-Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Compare means of two independent groups without assuming equal variances.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_groups=True,
    group_count=2,
    min_sample_size=10,
    recommended_sample_size=30,
    min_per_group=5,
    recommended_per_group=20,
    assumptions=[
        "Normality of the dependent variable in each group",
        "Independence of observations",
        "Continuous dependent variable"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="low",
    alternatives=["t_test_independent", "mann_whitney_u"],
    contraindications=[
        "Severe non-normality without large sample size",
        "Ordinal data"
    ],
    strengths=[
        "Does not require equal variances",
        "More robust than Student's t-test",
        "Recommended as default by many statisticians"
    ],
    limitations=[
        "Slightly less power than Student's t when variances are truly equal",
        "Still sensitive to extreme outliers"
    ],
    interpretation_template="A significant result (p < α) indicates the population means differ between groups."
))

register_method(MethodDefinition(
    method_id="t_test_paired",
    name="Paired Samples T-Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Compare means of a continuous variable measured twice on the same subjects.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_groups=False,  # Paired design doesn't have separate groups
    requires_features=True,  # Need two measurements
    min_features=2,
    max_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=10,
    recommended_sample_size=30,
    assumptions=[
        "Normality of the differences",
        "Paired/matched observations",
        "Continuous dependent variable"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    alternatives=["wilcoxon_signed_rank"],
    contraindications=[
        "Independent samples",
        "Non-normal differences with small sample"
    ],
    strengths=[
        "Controls for individual differences",
        "Higher power than independent t-test when pairing is valid"
    ],
    limitations=[
        "Requires true pairing/matching",
        "Sensitive to outliers in differences"
    ],
    interpretation_template="A significant result indicates the mean difference between conditions is non-zero."
))

register_method(MethodDefinition(
    method_id="mann_whitney_u",
    name="Mann-Whitney U Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Non-parametric comparison of distributions between two independent groups.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    requires_groups=True,
    group_count=2,
    min_sample_size=10,
    recommended_sample_size=20,
    min_per_group=5,
    recommended_per_group=10,
    assumptions=[
        "Independence of observations",
        "Ordinal or continuous dependent variable",
        "Similar distribution shapes (for comparing medians)"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    alternatives=["t_test_independent", "welch_t_test"],
    contraindications=[
        "Categorical/nominal outcomes"
    ],
    strengths=[
        "No normality assumption",
        "Robust to outliers",
        "Works with ordinal data"
    ],
    limitations=[
        "Less power than t-test when normality holds",
        "Tests distribution difference, not just central tendency",
        "Interpretation is about ranks, not raw values"
    ],
    interpretation_template="A significant result indicates one group tends to have higher values than the other."
))

register_method(MethodDefinition(
    method_id="wilcoxon_signed_rank",
    name="Wilcoxon Signed-Rank Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Non-parametric comparison of paired/matched observations.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    requires_features=True,
    min_features=2,
    max_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    min_sample_size=10,
    recommended_sample_size=20,
    assumptions=[
        "Paired/matched observations",
        "Symmetric distribution of differences (for median interpretation)"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    alternatives=["t_test_paired"],
    contraindications=[
        "Independent samples"
    ],
    strengths=[
        "No normality assumption",
        "Robust to outliers"
    ],
    limitations=[
        "Less power than paired t-test when normality holds"
    ],
    interpretation_template="A significant result indicates a systematic shift between conditions."
))

register_method(MethodDefinition(
    method_id="anova_one_way",
    name="One-Way ANOVA",
    category=ObjectiveCategory.COMPARATIVE,
    description="Compare means of a continuous variable across three or more independent groups.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_groups=True,
    group_count=None,  # 3 or more
    min_sample_size=20,
    recommended_sample_size=60,
    min_per_group=5,
    recommended_per_group=20,
    assumptions=[
        "Normality of residuals within each group",
        "Homogeneity of variance across groups",
        "Independence of observations"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    alternatives=["welch_anova", "kruskal_wallis"],
    contraindications=[
        "Only 2 groups (use t-test)",
        "Severe heterogeneity of variance",
        "Ordinal outcome"
    ],
    strengths=[
        "Tests overall group differences efficiently",
        "Can be followed by post-hoc tests"
    ],
    limitations=[
        "Does not indicate which groups differ",
        "Sensitive to variance heterogeneity",
        "Requires follow-up multiple comparisons"
    ],
    interpretation_template="A significant result indicates at least one group mean differs from the others."
))

register_method(MethodDefinition(
    method_id="kruskal_wallis",
    name="Kruskal-Wallis H Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Non-parametric comparison of distributions across three or more independent groups.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    requires_groups=True,
    group_count=None,  # 3 or more
    min_sample_size=15,
    recommended_sample_size=45,
    min_per_group=5,
    recommended_per_group=15,
    assumptions=[
        "Independence of observations",
        "Similar distribution shapes across groups"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    alternatives=["anova_one_way"],
    contraindications=[
        "Only 2 groups (use Mann-Whitney)"
    ],
    strengths=[
        "No normality assumption",
        "Works with ordinal data"
    ],
    limitations=[
        "Less power than ANOVA when assumptions met",
        "Does not indicate which groups differ"
    ],
    interpretation_template="A significant result indicates at least one group distribution differs."
))

register_method(MethodDefinition(
    method_id="chi_square_independence",
    name="Chi-Square Test of Independence",
    category=ObjectiveCategory.COMPARATIVE,
    description="Test association between two categorical variables.",
    requires_target=True,
    target_types={VariableType.NOMINAL, VariableType.BINARY, VariableType.ORDINAL},
    requires_groups=True,
    group_count=None,
    min_sample_size=20,
    recommended_sample_size=50,
    assumptions=[
        "Expected cell counts >= 5 in most cells",
        "Independence of observations"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    alternatives=["fisher_exact"],
    contraindications=[
        "Expected counts < 5 in many cells",
        "Continuous variables"
    ],
    strengths=[
        "Well-understood for categorical data",
        "No distribution assumptions"
    ],
    limitations=[
        "Requires adequate expected counts",
        "Does not indicate direction or strength of association"
    ],
    interpretation_template="A significant result indicates the variables are not independent."
))

register_method(MethodDefinition(
    method_id="fisher_exact",
    name="Fisher's Exact Test",
    category=ObjectiveCategory.COMPARATIVE,
    description="Exact test of association for 2x2 contingency tables.",
    requires_target=True,
    target_types={VariableType.NOMINAL, VariableType.BINARY},
    requires_groups=True,
    group_count=2,
    min_sample_size=5,
    recommended_sample_size=20,
    assumptions=[
        "2x2 contingency table",
        "Independence of observations"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    alternatives=["chi_square_independence"],
    contraindications=[
        "Large tables (computational burden)"
    ],
    strengths=[
        "Exact p-value, no approximation",
        "Works with small samples"
    ],
    limitations=[
        "Computationally intensive for large tables",
        "Conservative with very unbalanced margins"
    ],
    interpretation_template="A significant result indicates the variables are associated."
))


# -----------------------------------------------------------------------------
# ASSOCIATIONAL METHODS
# -----------------------------------------------------------------------------

register_method(MethodDefinition(
    method_id="pearson_correlation",
    name="Pearson Correlation",
    category=ObjectiveCategory.ASSOCIATIONAL,
    description="Measure linear association between two continuous variables.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_features=True,
    min_features=1,
    max_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=10,
    recommended_sample_size=30,
    assumptions=[
        "Linear relationship",
        "Bivariate normality (for inference)",
        "No extreme outliers"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="low",
    alternatives=["spearman_correlation"],
    contraindications=[
        "Non-linear relationships",
        "Ordinal data",
        "Outlier-contaminated data"
    ],
    strengths=[
        "Easy to interpret (-1 to 1 scale)",
        "Standard measure of linear relationship"
    ],
    limitations=[
        "Only detects linear relationships",
        "Sensitive to outliers",
        "Does not imply causation"
    ],
    interpretation_template="r indicates strength/direction of linear relationship. r²=proportion of variance explained."
))

register_method(MethodDefinition(
    method_id="spearman_correlation",
    name="Spearman Rank Correlation",
    category=ObjectiveCategory.ASSOCIATIONAL,
    description="Measure monotonic association between two variables.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    requires_features=True,
    min_features=1,
    max_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.ORDINAL},
    min_sample_size=10,
    recommended_sample_size=30,
    assumptions=[
        "Monotonic relationship",
        "Ordinal or continuous data"
    ],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    alternatives=["pearson_correlation", "kendall_tau"],
    contraindications=[
        "Need to measure specifically linear association"
    ],
    strengths=[
        "Detects monotonic (not just linear) relationships",
        "Robust to outliers",
        "Works with ordinal data"
    ],
    limitations=[
        "Cannot distinguish between different non-linear monotonic functions"
    ],
    interpretation_template="ρ indicates strength/direction of monotonic relationship."
))


# -----------------------------------------------------------------------------
# PREDICTIVE METHODS
# -----------------------------------------------------------------------------

register_method(MethodDefinition(
    method_id="linear_regression_simple",
    name="Simple Linear Regression",
    category=ObjectiveCategory.PREDICTIVE,
    description="Model a continuous outcome as a linear function of one predictor.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_features=True,
    min_features=1,
    max_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=20,
    recommended_sample_size=50,
    assumptions=[
        "Linearity of the relationship",
        "Independence of errors",
        "Normality of residuals",
        "Homoscedasticity (constant error variance)",
        "No influential outliers"
    ],
    parametric=True,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="low",
    alternatives=["robust_regression"],
    contraindications=[
        "Non-linear relationship",
        "Categorical outcome",
        "Heteroscedasticity"
    ],
    strengths=[
        "Highly interpretable coefficients",
        "Well-understood inference",
        "Prediction intervals available"
    ],
    limitations=[
        "Cannot capture non-linear patterns",
        "Sensitive to outliers"
    ],
    interpretation_template="β coefficient = change in Y for 1-unit change in X. R² = proportion of variance explained."
))

register_method(MethodDefinition(
    method_id="linear_regression_multiple",
    name="Multiple Linear Regression",
    category=ObjectiveCategory.PREDICTIVE,
    description="Model a continuous outcome as a linear function of multiple predictors.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_features=True,
    min_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY},
    min_sample_size=50,
    recommended_sample_size=100,
    assumptions=[
        "Linearity of the relationship",
        "Independence of errors",
        "Normality of residuals",
        "Homoscedasticity",
        "No multicollinearity",
        "No influential outliers"
    ],
    parametric=True,
    interpretability="high",
    complexity="medium",
    robustness_to_outliers="low",
    alternatives=["ridge_regression", "decision_tree_regression"],
    contraindications=[
        "High multicollinearity",
        "Categorical outcome",
        "n < 10 * number of predictors"
    ],
    strengths=[
        "Interpretable coefficients (with proper handling)",
        "Controls for confounders",
        "Standard inference available"
    ],
    limitations=[
        "Assumes linear relationships",
        "Sensitive to multicollinearity",
        "Coefficients change with variable scaling"
    ],
    interpretation_template="Each β = change in Y for 1-unit change in X, holding others constant."
))

register_method(MethodDefinition(
    method_id="logistic_regression_binary",
    name="Binary Logistic Regression",
    category=ObjectiveCategory.PREDICTIVE,
    description="Model a binary outcome as a function of one or more predictors.",
    requires_target=True,
    target_types={VariableType.BINARY},
    requires_features=True,
    min_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY, VariableType.ORDINAL},
    min_sample_size=50,
    recommended_sample_size=100,
    min_per_group=20,  # Events per variable rule
    assumptions=[
        "Binary outcome",
        "Independence of observations",
        "No multicollinearity",
        "Linear relationship between predictors and log-odds",
        "No influential outliers",
        "Adequate events per variable (EPV >= 10)"
    ],
    parametric=True,
    interpretability="high",
    complexity="medium",
    alternatives=["decision_tree_classification", "naive_bayes"],
    contraindications=[
        "Continuous outcome",
        "Rare events with small sample",
        "Perfect separation"
    ],
    strengths=[
        "Interpretable odds ratios",
        "Produces probabilities",
        "Widely understood in applied fields"
    ],
    limitations=[
        "Assumes linear log-odds",
        "Sensitive to rare events",
        "Can fail with perfect separation"
    ],
    interpretation_template="exp(β) = odds ratio; change in odds for 1-unit increase in predictor."
))

register_method(MethodDefinition(
    method_id="decision_tree_classification",
    name="Decision Tree (Classification)",
    category=ObjectiveCategory.PREDICTIVE,
    description="Non-parametric classifier using recursive partitioning.",
    requires_target=True,
    target_types={VariableType.BINARY, VariableType.NOMINAL},
    requires_features=True,
    min_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY, VariableType.NOMINAL, VariableType.ORDINAL},
    min_sample_size=30,
    recommended_sample_size=100,
    assumptions=[],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    robustness_to_missing="medium",
    alternatives=["random_forest_classification", "logistic_regression_binary"],
    contraindications=[
        "Need for probability calibration",
        "Complex additive relationships"
    ],
    strengths=[
        "No assumptions about data distribution",
        "Handles mixed variable types",
        "Highly interpretable (visual rules)",
        "Automatic feature selection"
    ],
    limitations=[
        "Prone to overfitting",
        "Unstable (small data changes alter tree)",
        "Poor with additive relationships"
    ],
    interpretation_template="Follow path from root to leaf based on feature values to get prediction."
))

register_method(MethodDefinition(
    method_id="decision_tree_regression",
    name="Decision Tree (Regression)",
    category=ObjectiveCategory.PREDICTIVE,
    description="Non-parametric regression using recursive partitioning.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_features=True,
    min_features=1,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY, VariableType.NOMINAL, VariableType.ORDINAL},
    min_sample_size=30,
    recommended_sample_size=100,
    assumptions=[],
    parametric=False,
    interpretability="high",
    complexity="low",
    robustness_to_outliers="high",
    alternatives=["random_forest_regression", "linear_regression_multiple"],
    contraindications=[
        "Smooth continuous relationships"
    ],
    strengths=[
        "No assumptions about data distribution",
        "Captures non-linear relationships",
        "Handles mixed variable types"
    ],
    limitations=[
        "Step-function predictions (not smooth)",
        "Prone to overfitting"
    ],
    interpretation_template="Terminal nodes give mean prediction for observations matching that path."
))

register_method(MethodDefinition(
    method_id="random_forest_classification",
    name="Random Forest (Classification)",
    category=ObjectiveCategory.PREDICTIVE,
    description="Ensemble of decision trees for robust classification.",
    requires_target=True,
    target_types={VariableType.BINARY, VariableType.NOMINAL},
    requires_features=True,
    min_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY, VariableType.NOMINAL, VariableType.ORDINAL},
    min_sample_size=100,
    recommended_sample_size=500,
    assumptions=[],
    parametric=False,
    interpretability="low",
    complexity="high",
    robustness_to_outliers="high",
    robustness_to_missing="medium",
    alternatives=["decision_tree_classification", "gradient_boosting"],
    contraindications=[
        "Need for interpretable model",
        "Very small datasets"
    ],
    strengths=[
        "High predictive accuracy",
        "Handles high-dimensional data",
        "Built-in feature importance",
        "Resistant to overfitting (vs single tree)"
    ],
    limitations=[
        "Black-box model",
        "Computationally intensive",
        "Can be slow for large datasets"
    ],
    interpretation_template="Vote/average across trees. Feature importance available but not individual predictions."
))

register_method(MethodDefinition(
    method_id="random_forest_regression",
    name="Random Forest (Regression)",
    category=ObjectiveCategory.PREDICTIVE,
    description="Ensemble of decision trees for robust regression.",
    requires_target=True,
    target_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    requires_features=True,
    min_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE, VariableType.BINARY, VariableType.NOMINAL, VariableType.ORDINAL},
    min_sample_size=100,
    recommended_sample_size=500,
    assumptions=[],
    parametric=False,
    interpretability="low",
    complexity="high",
    robustness_to_outliers="high",
    alternatives=["decision_tree_regression", "linear_regression_multiple"],
    contraindications=[
        "Need for interpretable model"
    ],
    strengths=[
        "Captures complex non-linear relationships",
        "Feature importance available"
    ],
    limitations=[
        "Cannot extrapolate beyond training range",
        "Black-box model"
    ],
    interpretation_template="Average prediction across trees. Cannot interpret individual feature effects easily."
))


# -----------------------------------------------------------------------------
# EXPLORATORY METHODS
# -----------------------------------------------------------------------------

register_method(MethodDefinition(
    method_id="pca",
    name="Principal Component Analysis (PCA)",
    category=ObjectiveCategory.EXPLORATORY,
    description="Reduce dimensionality by finding orthogonal components of maximum variance.",
    requires_target=False,
    requires_features=True,
    min_features=3,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=50,
    recommended_sample_size=100,
    assumptions=[
        "Continuous/interval data",
        "Linear relationships among variables",
        "No extreme outliers",
        "Adequate sample size (N > number of variables)"
    ],
    parametric=False,
    interpretability="medium",
    complexity="medium",
    robustness_to_outliers="low",
    alternatives=["factor_analysis"],
    contraindications=[
        "Categorical variables",
        "Non-linear relationships",
        "Outlier-contaminated data"
    ],
    strengths=[
        "Reduces dimensionality",
        "Removes multicollinearity",
        "Identifies underlying structure"
    ],
    limitations=[
        "Components can be hard to interpret",
        "Sensitive to variable scaling",
        "Assumes linear relationships"
    ],
    interpretation_template="Components are weighted combinations of original variables explaining decreasing variance."
))

register_method(MethodDefinition(
    method_id="kmeans_clustering",
    name="K-Means Clustering",
    category=ObjectiveCategory.EXPLORATORY,
    description="Partition data into K clusters based on feature similarity.",
    requires_target=False,
    requires_features=True,
    min_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=30,
    recommended_sample_size=100,
    assumptions=[
        "Spherical cluster shapes",
        "Similar cluster sizes",
        "Continuous/interval features"
    ],
    parametric=False,
    interpretability="medium",
    complexity="low",
    robustness_to_outliers="low",
    alternatives=["hierarchical_clustering", "dbscan"],
    contraindications=[
        "Non-spherical clusters",
        "Varying cluster densities",
        "Categorical features"
    ],
    strengths=[
        "Fast and scalable",
        "Easy to implement",
        "Works well with spherical clusters"
    ],
    limitations=[
        "Must specify K in advance",
        "Sensitive to initialization",
        "Sensitive to outliers"
    ],
    interpretation_template="Each cluster centroid represents the 'typical' characteristics of that group."
))

register_method(MethodDefinition(
    method_id="hierarchical_clustering",
    name="Hierarchical Clustering",
    category=ObjectiveCategory.EXPLORATORY,
    description="Build a tree of nested clusters based on distance.",
    requires_target=False,
    requires_features=True,
    min_features=2,
    feature_types={VariableType.CONTINUOUS, VariableType.DISCRETE},
    min_sample_size=20,
    recommended_sample_size=100,
    assumptions=[
        "Meaningful distance metric exists"
    ],
    parametric=False,
    interpretability="high",
    complexity="medium",
    robustness_to_outliers="medium",
    alternatives=["kmeans_clustering"],
    contraindications=[
        "Very large datasets (computational burden)"
    ],
    strengths=[
        "No need to pre-specify K",
        "Produces interpretable dendrogram",
        "Multiple cluster solutions available"
    ],
    limitations=[
        "O(n²) or O(n³) complexity",
        "Cannot undo merge/split decisions"
    ],
    interpretation_template="Dendrogram shows hierarchical relationships; cut at different heights for different K."
))


# =============================================================================
# OBJECTIVE CLASSIFICATION RULES
# =============================================================================

# Keywords mapped to objective categories (for text parsing)
OBJECTIVE_KEYWORDS = {
    ObjectiveCategory.DESCRIPTIVE: [
        "describe", "summarize", "distribution", "profile", "characterize",
        "mean", "median", "variance", "frequency", "count", "histogram",
        "what is the average", "how spread", "typical"
    ],
    ObjectiveCategory.COMPARATIVE: [
        "compare", "differ", "difference", "versus", "vs", "between groups",
        "more than", "less than", "significant difference", "effect of",
        "treatment effect", "group comparison", "better", "worse"
    ],
    ObjectiveCategory.ASSOCIATIONAL: [
        "correlate", "association", "relationship", "related", "linked",
        "connection", "covary", "goes with", "associated with"
    ],
    ObjectiveCategory.PREDICTIVE: [
        "predict", "forecast", "model", "estimate", "regression",
        "classify", "classification", "what will", "future", "outcome",
        "risk score", "probability of"
    ],
    ObjectiveCategory.CAUSAL: [
        "cause", "causal", "impact", "effect on", "because of",
        "leads to", "results in", "intervention", "treatment"
    ],
    ObjectiveCategory.EXPLORATORY: [
        "explore", "discover", "pattern", "cluster", "segment",
        "group", "reduce dimension", "structure", "underlying"
    ],
    ObjectiveCategory.TIME_SERIES: [
        "time series", "trend", "seasonal", "temporal", "forecast",
        "over time", "monthly", "weekly", "daily", "quarterly"
    ]
}


# =============================================================================
# SAMPLE SIZE GUIDANCE
# =============================================================================

SAMPLE_SIZE_GUIDANCE = {
    "small": {
        "threshold": 30,
        "implications": [
            "Central Limit Theorem may not apply",
            "Non-parametric methods preferred",
            "Effect size estimates will have wide confidence intervals",
            "Power may be insufficient to detect small effects"
        ]
    },
    "moderate": {
        "threshold": 200,
        "implications": [
            "Most standard methods applicable",
            "Moderate power for typical effect sizes"
        ]
    },
    "large": {
        "threshold": float('inf'),
        "implications": [
            "Even small effects may be statistically significant",
            "Practical significance should be emphasized over p-values",
            "Complex models can be estimated"
        ]
    }
}


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_methods_by_category(category: ObjectiveCategory) -> List[MethodDefinition]:
    """Return all methods for a given objective category."""
    return [m for m in METHOD_REGISTRY.values() if m.category == category]


def get_method(method_id: str) -> Optional[MethodDefinition]:
    """Retrieve a method by ID."""
    return METHOD_REGISTRY.get(method_id)


def get_all_methods() -> List[MethodDefinition]:
    """Return all registered methods."""
    return list(METHOD_REGISTRY.values())


def get_parametric_alternatives(method_id: str) -> List[str]:
    """Get non-parametric alternatives for a parametric method."""
    method = get_method(method_id)
    if method and method.parametric:
        return [alt for alt in method.alternatives 
                if get_method(alt) and not get_method(alt).parametric]
    return []


def get_sample_size_category(n: int) -> str:
    """Categorize sample size."""
    if n < SAMPLE_SIZE_GUIDANCE["small"]["threshold"]:
        return "small"
    elif n < SAMPLE_SIZE_GUIDANCE["moderate"]["threshold"]:
        return "moderate"
    else:
        return "large"
