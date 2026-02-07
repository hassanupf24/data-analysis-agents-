import numpy as np
import pandas as pd
from scipy import stats
from typing import Tuple, Optional, Dict
from .schemas import DriftMethod

def calculate_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10, bucket_type: str = 'bins') -> float:
    """
    Calculate the Population Stability Index (PSI) to compare two distributions.
    A PSI < 0.1 indicates no meaningful shift.
    0.1 <= PSI < 0.2 indicates moderate shift.
    PSI >= 0.2 indicates significant shift.
    """
    
    def scale_range(input, min, max):
        input += (1e-6)  # specific small value to avoid zero division
        input /= (1 + 2e-6) # Scale to slightly less than 1
        return input * (max - min) + min

    breakpoints = np.arange(0, buckets + 1) / (buckets) * 100

    if bucket_type == 'bins':
        try:
            # Create bins based on expected distribution (reference)
            breakpoints = np.percentile(expected, breakpoints)
        except:
             # Fallback if percentile fails (e.g. too few unique values)
             breakpoints = np.linspace(np.min(expected), np.max(expected), buckets + 1)

    # Handle unique values being too small for number of buckets
    breakpoints = np.unique(breakpoints) 
    if len(breakpoints) < 2:
         # If essentially single value, can't meaningfuly bin. 
         # return 0 if means allow, else high. 
         # Here we assume if both are same value, PSI is 0.
         if np.mean(expected) == np.mean(actual):
             return 0.0
         return 1.0 # arbitrary high

    expected_percents = np.histogram(expected, breakpoints)[0] / len(expected)
    actual_percents = np.histogram(actual, breakpoints)[0] / len(actual)

    # Avoid zero division
    expected_percents = np.where(expected_percents == 0, 0.0001, expected_percents)
    actual_percents = np.where(actual_percents == 0, 0.0001, actual_percents)

    psi_values = (expected_percents - actual_percents) * np.log(expected_percents / actual_percents)
    
    # Clip negative values that might arise from floating point issues (unlikely but safe)
    psi_values = np.clip(psi_values, 0, None)
    
    psi_total = np.sum(psi_values)
    return float(psi_total)

def calculate_ks_test(ref_data: pd.Series, cur_data: pd.Series) -> Tuple[float, float]:
    """
    Kolmogorov-Smirnov test for numerical data.
    Returns (statistic, p_value).
    """
    # Remove NaNs
    ref_clean = ref_data.dropna()
    cur_clean = cur_data.dropna()
    
    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0, 1.0 # No data, assume no drift (or handle as error)

    statistic, p_value = stats.ks_2samp(ref_clean, cur_clean)
    return float(statistic), float(p_value)

def calculate_chi_square(ref_data: pd.Series, cur_data: pd.Series) -> Tuple[float, float, float]:
    """
    Chi-Square test for categorical data.
    Returns (statistic, p_value, cramers_v_ish_score).
    """
    # Align categories
    ref_counts = ref_data.value_counts(normalize=False)
    cur_counts = cur_data.value_counts(normalize=False)
    
    all_cats = set(ref_counts.index) | set(cur_counts.index)
    
    ref_aligned = ref_counts.reindex(all_cats, fill_value=0) + 0.5 # Add smoothing
    cur_aligned = cur_counts.reindex(all_cats, fill_value=0) + 0.5 # Add smoothing
    
    # We need frequencies, but chi2_contingency wants a contingency table or observed/expected.
    # Actually, for "Drift", we typically treat Ref as expected distribution.
    # However, standard chi-square test for independence or goodness of fit.
    # Let's use contingency table for homogeneity.
    
    # Contingency table:
    #        Cat1 Cat2 ...
    # Ref     10   20
    # Cur     15   25
    
    observed = np.array([ref_aligned.values, cur_aligned.values])
    
    chi2, p, dof, _ = stats.chi2_contingency(observed)
    
    # Effect size (Cramer's V or similar)
    n = np.sum(observed)
    min_dim = min(observed.shape) - 1
    cramers_v = np.sqrt(chi2 / (n * min_dim)) if min_dim > 0 else 0.0

    return float(chi2), float(p), float(cramers_v)

def calculate_wasserstein(ref_data: pd.Series, cur_data: pd.Series) -> float:
    """
    Wasserstein Distance (Earth Mover's Distance).
    Good for magnitude of change in numerical data.
    """
    ref_clean = ref_data.dropna()
    cur_clean = cur_data.dropna()
    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0
    
    return float(stats.wasserstein_distance(ref_clean, cur_clean))

def check_categorical_drift(ref_data: pd.Series, cur_data: pd.Series) -> Tuple[bool, float, float, DriftMethod]:
    """
    Orchestrates categorical drift check. 
    Prefer PSI for stability measurement, Chi-Square for statistical significance.
    """
    # Use PSI as the primary 'magnitude' metric for drift score
    # First, we need to map categories to codes or process counts
    
    # Get unique categories
    ref_counts = ref_data.value_counts(normalize=True)
    cur_counts = cur_data.value_counts(normalize=True)
    
    all_cats = list(set(ref_counts.index) | set(cur_counts.index))
    
    # Vectorize
    ref_vec = np.array([ref_counts.get(c, 0) for c in all_cats])
    cur_vec = np.array([cur_counts.get(c, 0) for c in all_cats])
    
    # Simple L1 or PSI on probabilities
    # PSI needs counts or reasonably binned probs. We can use the probs directly as bins.
    
    # Calculate PSI on the categorical distribution
    # We treat the vectors as 'histogram' buckets.
    # Avoid zeros
    ref_vec = np.where(ref_vec == 0, 0.0001, ref_vec)
    cur_vec = np.where(cur_vec == 0, 0.0001, cur_vec)
    
    psi_values = (ref_vec - cur_vec) * np.log(ref_vec / cur_vec)
    psi = np.sum(np.clip(psi_values, 0, None))
    
    # Also run Chi-Square for p-value
    chi2, p_value, _ = calculate_chi_square(ref_data, cur_data)
    
    return psi > 0.2, psi, p_value, DriftMethod.PSI

def check_numerical_drift(ref_data: pd.Series, cur_data: pd.Series) -> Tuple[bool, float, float, DriftMethod]:
    """
    Orchestrates numerical drift check.
    Uses KS Test for p-value and PSI/Wasserstein for magnitude.
    """
    # KS Test
    ks_stat, ks_p = calculate_ks_test(ref_data, cur_data)
    
    # PSI
    psi = calculate_psi(ref_data.dropna().values, cur_data.dropna().values)
    
    # Decision Logic:
    # A low p-value (e.g. < 0.05) means distributions are different.
    # A high PSI (e.g. > 0.1) means the difference is meaningful/large.
    # We follow "Conservative drift risk": 
    # Flag drift ONLY if p-value is significant AND effect size (PSI) is meaningful.
    # If p-value is low but PSI is low, it might be just large sample size detecting tiny drift -> Not meaningful risk.
    
    is_drift = (ks_p < 0.05) and (psi > 0.1)
    
    return is_drift, psi, ks_p, DriftMethod.KS_TEST
