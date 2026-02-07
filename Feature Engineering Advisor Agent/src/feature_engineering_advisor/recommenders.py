import numpy as np
from typing import List, Dict, Any

from .schemas import (
    FeatureAnalysis, FeatureRecommendation, FeatureAction, TransformationType, 
    DataType, FeatureEngineeringRequest, LeakageAlert, LeakageRiskLevel
)

class EngineeringRecommender:
    def __init__(self, request: FeatureEngineeringRequest):
        self.request = request

    def generate_recommendations(
        self, 
        analyses: List[FeatureAnalysis], 
        leakage_alerts: List[LeakageAlert]
    ) -> List[FeatureRecommendation]:
        
        recommendations = []
        leakage_map = {alert.feature_name: alert for alert in leakage_alerts}

        for analysis in analyses:
            feature_name = analysis.feature_name
            
            # 1. Check for Leakage/Exclusion first
            if feature_name in leakage_map:
                alert = leakage_map[feature_name]
                if alert.risk_level == LeakageRiskLevel.HIGH:
                    recommendations.append(FeatureRecommendation(
                        feature_name=feature_name,
                        action=FeatureAction.DROP,
                        recommended_transformation=TransformationType.NONE,
                        rationale=f"High risk of target leakage detected: {alert.reason} ({alert.evidence}).",
                    ))
                    continue

            # 2. Check for Constant or ID
            if analysis.is_constant:
                recommendations.append(FeatureRecommendation(
                    feature_name=feature_name,
                    action=FeatureAction.DROP,
                    recommended_transformation=TransformationType.NONE,
                    rationale="Feature is constant (single unique value) and carries no information."
                ))
                continue
                
            if analysis.is_id_candidate:
                recommendations.append(FeatureRecommendation(
                    feature_name=feature_name,
                    action=FeatureAction.DROP,
                    recommended_transformation=TransformationType.NONE,
                    rationale="Feature appears to be a unique identifier (high cardinality, unique per row). Likely not predictive and validation sensitive."
                ))
                continue

            # 3. Type-based recommendations
            rec = None
            if analysis.detected_type == DataType.NUMERICAL:
                rec = self._suggest_numerical(analysis)
            elif analysis.detected_type == DataType.CATEGORICAL:
                rec = self._suggest_categorical(analysis)
            elif analysis.detected_type == DataType.DATETIME:
                 rec = self._suggest_datetime(analysis)
            elif analysis.detected_type == DataType.TEXT:
                 rec = self._suggest_text(analysis)
            
            if rec:
                recommendations.append(rec)
            else:
                 recommendations.append(FeatureRecommendation(
                    feature_name=feature_name,
                    action=FeatureAction.KEEP,
                    recommended_transformation=TransformationType.NONE,
                    rationale="No specific transformation heuristic triggered. Keep as is."
                ))

        return recommendations

    def _suggest_numerical(self, analysis: FeatureAnalysis) -> FeatureRecommendation:
        # Skewness check
        if analysis.skewness is not None and abs(analysis.skewness) > self.request.skew_threshold:
             return FeatureRecommendation(
                feature_name=analysis.feature_name,
                action=FeatureAction.TRANSFORM,
                recommended_transformation=TransformationType.LOG_TRANSFORM,
                alternative_transformations=[TransformationType.SCALING_STANDARD, TransformationType.BINNING],
                rationale=f"High skewness detectable ({analysis.skewness:.2f}). Log transform often helps linear models and neural networks handle skewed distributions."
            )
        
        # Default scaling
        return FeatureRecommendation(
            feature_name=analysis.feature_name,
            action=FeatureAction.TRANSFORM,
            recommended_transformation=TransformationType.SCALING_STANDARD,
            alternative_transformations=[TransformationType.SCALING_MINMAX],
            rationale="Numerical features usually benefit from scaling (StandardScaler) to center mean at 0 and variance at 1."
        )

    def _suggest_categorical(self, analysis: FeatureAnalysis) -> FeatureRecommendation:
        if analysis.unique_count <= 2:
            return FeatureRecommendation(
                feature_name=analysis.feature_name,
                action=FeatureAction.TRANSFORM,
                recommended_transformation=TransformationType.ORDINAL_ENCODING, # Binary essentially
                rationale="Binary categorical feature (2 unique values). Simple ordinal/binary encoding is sufficient."
            )
            
        if analysis.unique_count <= self.request.max_categories_for_one_hot:
            return FeatureRecommendation(
                feature_name=analysis.feature_name,
                action=FeatureAction.TRANSFORM,
                recommended_transformation=TransformationType.ONE_HOT_ENCODING,
                rationale=f"Low cardinality ({analysis.unique_count} unique values). One-Hot Encoding is ideal to capture nominal differences without imposing order."
            )
        else:
             return FeatureRecommendation(
                feature_name=analysis.feature_name,
                action=FeatureAction.TRANSFORM,
                recommended_transformation=TransformationType.TARGET_ENCODING if self.request.target_column else TransformationType.ORDINAL_ENCODING,
                alternative_transformations=[TransformationType.ORDINAL_ENCODING],
                rationale=f"High cardinality ({analysis.unique_count} unique values). One-Hot would create too many dimensions. Target Encoding (if supervised) or Ordinal Encoding is preferred."
            )

    def _suggest_datetime(self, analysis: FeatureAnalysis) -> FeatureRecommendation:
        return FeatureRecommendation(
            feature_name=analysis.feature_name,
            action=FeatureAction.TRANSFORM,
            recommended_transformation=TransformationType.DATE_COMPONENT_EXTRACTION,
            rationale="Raw datetime objects are not machine readable. Extract components (Year, Month, Day, DayOfWeek) to capture cyclical and trend patterns."
        )

    def _suggest_text(self, analysis: FeatureAnalysis) -> FeatureRecommendation:
        return FeatureRecommendation(
            feature_name=analysis.feature_name,
            action=FeatureAction.TRANSFORM,
            recommended_transformation=TransformationType.TEXT_VECTORIZATION,
            rationale="Unstructured text detected. TF-IDF or Count Vectorization is required to convert text to numeric features."
        )
