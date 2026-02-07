import pandas as pd
import logging
from typing import List, Dict, Any

from .schemas import (
    AssumptionCheckInput, 
    AssumptionReport, 
    DiagnosticResult, 
    AnalysisType,
    ColumnRole
)
from .diagnostics import DiagnosticTests

logger = logging.getLogger(__name__)

class AssumptionCheckerAgent:
    def __init__(self):
        self.diagnostics = DiagnosticTests()

    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point.
        """
        # Validate Input
        try:
            payload = AssumptionCheckInput(**input_data)
        except Exception as e:
            raise ValueError(f"Input validation failed: {str(e)}")

        df = pd.DataFrame(payload.data)
        config = payload.config
        
        # Route to handler
        if payload.analysis_type == AnalysisType.T_TEST_IND:
            report = self._check_t_test(df, payload.variables, config.alpha)
        elif payload.analysis_type == AnalysisType.ANOVA_ONE_WAY:
            report = self._check_anova(df, payload.variables, config.alpha)
        elif payload.analysis_type == AnalysisType.LINEAR_REGRESSION:
            report = self._check_regression(df, payload.variables, config.alpha)
        else:
            raise NotImplementedError(f"Analysis type {payload.analysis_type} not implemented")

        return report.dict()

    def _check_t_test(self, df: pd.DataFrame, vars, alpha: float) -> AssumptionReport:
        target = vars.target
        group_col = vars.group
        
        if not group_col:
            raise ValueError("Group column required for T-Test")
            
        unique_groups = df[group_col].dropna().unique()
        if len(unique_groups) != 2:
            return self._create_failure_report(
                AnalysisType.T_TEST_IND, 
                f"T-Test requires exactly 2 groups, found {len(unique_groups)} in column '{group_col}'."
            )

        results = []
        implications = []
        overall_pass = True
        
        # 1. Normality per group
        for g_val in unique_groups:
            subset = df[df[group_col] == g_val][target]
            stat, p, passed, msg = self.diagnostics.check_normality(subset, alpha)
            
            results.append(DiagnosticResult(
                assumption_name="Normality",
                test_name=f"Shapiro/Normaltest (Group={g_val})",
                statistic=stat,
                p_value=p,
                passed=passed,
                details=msg,
                severity="warning"
            ))
            
            if not passed:
                implications.append(f"Group '{g_val}' may not be normally distributed. Consider Mann-Whitney U test.")
                overall_pass = False

        # 2. Homogeneity of Variance
        groups_data = [df[df[group_col] == g][target] for g in unique_groups]
        stat, p, passed, msg = self.diagnostics.check_homogeneity(groups_data, alpha)
        results.append(DiagnosticResult(
            assumption_name="Homogeneity of Variance",
            test_name="Levene's Test",
            statistic=stat,
            p_value=p,
            passed=passed,
            details=msg
        ))
        
        if not passed:
            implications.append("Variances are unequal. Use Welch's t-test instead of Student's t-test.")
            overall_pass = False # Warn but don't hard fail analysis if Welch is an option

        # 3. Sample Size
        n_total = len(df)
        _, passed, msg = self.diagnostics.check_sample_size(n_total)
        results.append(DiagnosticResult(
            assumption_name="Sample Size",
            test_name="N Check",
            statistic=n_total,
            p_value=None,
            passed=passed,
            details=msg
        ))
        
        if not passed:
            implications.append("Sample size is small. Results may be unstable.")
            overall_pass = False

        status = "PASS" if overall_pass else "WARNING"
        
        return AssumptionReport(
            analysis_type=AnalysisType.T_TEST_IND,
            total_samples=n_total,
            overall_status=status,
            diagnostics=results,
            implications=implications,
            limitations=["Assumes independent observations."]
        )

    def _check_anova(self, df: pd.DataFrame, vars, alpha: float) -> AssumptionReport:
        target = vars.target
        group_col = vars.group
        
        if not group_col:
            raise ValueError("Group column required for ANOVA")
            
        unique_groups = df[group_col].dropna().unique()
        if len(unique_groups) < 3:
             # Technically ANOVA works for 2, but usually implies >2 (otherwise t-test)
             pass 

        results = []
        implications = []
        overall_pass = True

        # 1. Normality (residuals proxy via groups)
        # Check normality of each group
        for g_val in unique_groups:
            subset = df[df[group_col] == g_val][target]
            stat, p, passed, msg = self.diagnostics.check_normality(subset, alpha)
            results.append(DiagnosticResult(
                assumption_name="Normality",
                test_name=f"Normality Check (Group={g_val})",
                statistic=stat,
                p_value=p,
                passed=passed,
                details=msg,
                severity="warning"
            ))
            if not passed:
                overall_pass = False
                implications.append(f"Group '{g_val}' non-normal. ANOVA is robust, but consider Kruskal-Wallis if severe.")

        # 2. Homogeneity
        groups_data = [df[df[group_col] == g][target] for g in unique_groups]
        stat, p, passed, msg = self.diagnostics.check_homogeneity(groups_data, alpha)
        results.append(DiagnosticResult(
            assumption_name="Homogeneity of Variance",
            test_name="Levene's Test",
            statistic=stat,
            p_value=p,
            passed=passed,
            details=msg
        ))
        
        if not passed:
            overall_pass = False
            implications.append("Unequal variances detected. Use Welch's ANOVA.")

        status = "PASS" if overall_pass else "WARNING"
        
        return AssumptionReport(
            analysis_type=AnalysisType.ANOVA_ONE_WAY,
            total_samples=len(df),
            overall_status=status,
            diagnostics=results,
            implications=implications,
            limitations=["Assumes independent groups."]
        )

    def _check_regression(self, df: pd.DataFrame, vars, alpha: float) -> AssumptionReport:
        # For regression, we check the dependent variable (Target) normality and outliers
        target = vars.target
        features = vars.features or []
        
        results = []
        implications = []
        overall_pass = True
        
        # 1. Target Normality (Crude proxy for residuals in pre-analysis)
        stat, p, passed, msg = self.diagnostics.check_normality(df[target], alpha)
        results.append(DiagnosticResult(
            assumption_name="Normality (Target)",
            test_name="Distribution Check",
            statistic=stat,
            p_value=p,
            passed=passed,
            details=msg,
            severity="warning"
        ))
        if not passed:
            implications.append("Target variable is not normal. Check residuals after fitting, or consider transformation.")

        # 2. Linearity (Pearson Correlation with numerical features)
        # Only if features provided
        if features:
            for f in features:
                if pd.api.types.is_numeric_dtype(df[f]):
                    corr = df[target].corr(df[f])
                    # Weak check: just reporting it
                    results.append(DiagnosticResult(
                        assumption_name="Linearity",
                        test_name=f"Pearson Corr ({f})",
                        statistic=corr,
                        p_value=None,
                        passed=True, # Correlation doesn't 'fail', but 0 might be bad
                        details=f"Correlation with target: {corr:.2f}"
                    ))

        # 3. Outliers
        n_out, passed, msg = self.diagnostics.check_outliers_iqr(df[target])
        results.append(DiagnosticResult(
            assumption_name="Outliers",
            test_name="IQR Check",
            statistic=n_out,
            p_value=None,
            passed=passed,
            details=msg
        ))
        if not passed:
            overall_pass = False
            implications.append("Outliers detected in target. May influence least-squares estimates.")

        status = "PASS" if overall_pass else "WARNING"

        return AssumptionReport(
            analysis_type=AnalysisType.LINEAR_REGRESSION,
            total_samples=len(df),
            overall_status=status,
            diagnostics=results,
            implications=implications,
            limitations=["Full regression assumptions (homoscedasticity of residuals) require model fitting."]
        )

    def _create_failure_report(self, analysis_type: AnalysisType, message: str) -> AssumptionReport:
        return AssumptionReport(
            analysis_type=analysis_type,
            total_samples=0,
            overall_status="FAIL",
            diagnostics=[],
            implications=[message],
            limitations=[]
        )
