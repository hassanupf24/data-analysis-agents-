import pandas as pd
from typing import Dict, Any, Union

from .schemas import (
    FeatureEngineeringRequest, FeatureEngineeringResponse, FeatureAction
)
from .analyzers import DataAnalyzer
from .recommenders import EngineeringRecommender
from .utils import setup_logger

logger = setup_logger()

class FeatureEngineeringAdvisor:
    """
    Agent responsible for recommending feature engineering strategies without altering data.
    """
    
    def __init__(self):
        pass

    def run(self, df: pd.DataFrame, request: FeatureEngineeringRequest) -> FeatureEngineeringResponse:
        """
        Main execution method for the agent.
        """
        logger.info("Starting Feature Engineering Advisor run.")
        logger.info(f"Target Column: {request.target_column} | Problem Type: {request.problem_type}")
        
        # 1. Validation
        if request.target_column and request.target_column not in df.columns:
            logger.error(f"Target column '{request.target_column}' not found in dataframe.")
            raise ValueError(f"Target column '{request.target_column}' not found in dataframe.")

        # 2. Analysis Phase
        logger.info("Running Data Analysis...")
        analyzer = DataAnalyzer(df, request.target_column)
        analyses = analyzer.analyze_types()
        
        # 3. Leakage Detection
        logger.info("Checking for Leakage...")
        leakage_alerts = analyzer.check_leakage(analyses, request.correlation_threshold)
        if leakage_alerts:
            logger.warning(f"Detected {len(leakage_alerts)} potential leakage risks.")

        # 4. Recommendation Phase
        logger.info("Generating Recommendations...")
        recommender = EngineeringRecommender(request)
        recommendations = recommender.generate_recommendations(analyses, leakage_alerts)

        # 5. Summarize
        dropped_features = [rec.feature_name for rec in recommendations if rec.action == FeatureAction.DROP]
        
        analysis_summary = {
            "total_features": len(analyses),
            "dropped_features_count": len(dropped_features),
            "leakage_alerts_count": len(leakage_alerts),
            "numerical_features": len([a for a in analyses if a.detected_type == "numerical"]),
            "categorical_features": len([a for a in analyses if a.detected_type == "categorical"])
        }
        
        pipeline_steps = self._generate_pipeline_summary(recommendations)

        logger.info("Run complete.")
        
        return FeatureEngineeringResponse(
            analysis_summary=analysis_summary,
            features_analysis=analyses,
            recommendations=recommendations,
            leakage_alerts=leakage_alerts,
            excluded_features=dropped_features,
            pipeline_steps_suggestion=pipeline_steps
        )

    def _generate_pipeline_summary(self, recommendations) -> list:
        steps = []
        # Group by transform type for summary
        transforms = {}
        for rec in recommendations:
            if rec.action == FeatureAction.TRANSFORM:
                t_type = rec.recommended_transformation
                if t_type not in transforms:
                    transforms[t_type] = []
                transforms[t_type].append(rec.feature_name)
        
        if "imputation" in transforms: # If we implemented imputation logic
             steps.append(f"Impute missing values for {len(transforms['imputation'])} columns.")
             
        if "date_component_extraction" in transforms:
            steps.append(f"Extract date components (Year, Month, etc.) for: {', '.join(transforms['date_component_extraction'])}")
            
        if "one_hot_encoding" in transforms:
             steps.append(f"Apply One-Hot Encoding to: {', '.join(transforms['one_hot_encoding'])}")
             
        if "ordinal_encoding" in transforms:
             steps.append(f"Apply Ordinal Encoding to: {', '.join(transforms['ordinal_encoding'])}")
             
        if "target_encoding" in transforms:
             steps.append(f"Apply Target Encoding to: {', '.join(transforms['target_encoding'])}")
             
        if "log_transform" in transforms:
             steps.append(f"Apply Log Transformation to skewed features: {', '.join(transforms['log_transform'])}")
             
        if "scaling_standard" in transforms:
             steps.append(f"Apply StandardScaler to numerical features: {len(transforms['scaling_standard'])} columns")
             
        if "text_vectorization" in transforms:
             steps.append(f"Vectorize text features: {', '.join(transforms['text_vectorization'])}")
             
        dropped = [rec.feature_name for rec in recommendations if rec.action == FeatureAction.DROP]
        if dropped:
            steps.append(f"Drop features: {', '.join(dropped)}")

        return steps

if __name__ == "__main__":
    # Simple CLI entry point for testing (though typically called as a library)
    pass
