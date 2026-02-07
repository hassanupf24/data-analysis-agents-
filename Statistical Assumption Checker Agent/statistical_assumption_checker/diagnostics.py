import numpy as np
import pandas as pd
from scipy import stats
from typing import Tuple, List, Optional
import logging

logger = logging.getLogger(__name__)

class DiagnosticTests:
    @staticmethod
    def check_normality(data: pd.Series, alpha: float = 0.05) -> Tuple[float, float, bool, str]:
        """
        Checks normality using Shapiro-Wilk (N < 5000) or D'Agostino's K^2 test (N >= 5000).
        """
        n = len(data)
        data = data.dropna()
        if len(data) < 3:
            return 0.0, 0.0, False, "Sample size too small for normality test (N < 3)"
        
        if len(data) < 5000:
            test_name = "Shapiro-Wilk"
            stat, p = stats.shapiro(data)
        else:
            test_name = "D'Agostino K^2"
            stat, p = stats.normaltest(data)
            
        passed = p > alpha
        msg = f"{test_name} test: p={p:.4f} > {alpha} indicates normality." if passed else f"{test_name} test: p={p:.4f} < {alpha} indicates non-normality."
        return stat, p, passed, msg

    @staticmethod
    def check_homogeneity(groups: List[pd.Series], alpha: float = 0.05) -> Tuple[float, float, bool, str]:
        """
        Checks homogeneity of variance using Levene's test (more robust to non-normality than Bartlett's).
        """
        # Remove NaNs from each group
        clean_groups = [g.dropna() for g in groups if len(g.dropna()) > 1]
        
        if len(clean_groups) < 2:
            return 0.0, 0.0, False, "At least two groups with N > 1 needed for variance check"

        stat, p = stats.levene(*clean_groups)
        passed = p > alpha
        msg = f"Levene's test: p={p:.4f} > {alpha} indicates equal variances." if passed else f"Levene's test: p={p:.4f} < {alpha} indicates unequal variances."
        return stat, p, passed, msg

    @staticmethod
    def check_independent_samples(n_total: int, assumption_text: str = "Observations are independent") -> bool:
        """
        Logical check/reminder. Cannot strictly be proven by simple stats without time/cluster info.
        This serves as a constraint logger.
        """
        return True # logic handled in agent reporting

    @staticmethod
    def check_sample_size(n: int, min_n: int = 30) -> Tuple[int, bool, str]:
        passed = n >= min_n
        msg = f"Sample size {n} meets recommended minimum ({min_n})." if passed else f"Sample size {n} is below recommended minimum ({min_n}). Central Limit Theorem may not apply."
        return n, passed, msg

    @staticmethod
    def check_outliers_iqr(data: pd.Series, threshold: float = 1.5) -> Tuple[int, bool, str]:
        """
        Checks for outliers using IQR method.
        """
        data = data.dropna()
        if len(data) == 0:
            return 0, True, "No data to check outliers"
            
        Q1 = data.quantile(0.25)
        Q3 = data.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - (threshold * IQR)
        upper_bound = Q3 + (threshold * IQR)
        
        outliers = data[(data < lower_bound) | (data > upper_bound)]
        n_outliers = len(outliers)
        
        passed = n_outliers == 0
        pc = (n_outliers / len(data)) * 100
        msg = f"No outliers found." if passed else f"Found {n_outliers} outliers ({pc:.1f}% of data)."
        return n_outliers, passed, msg
