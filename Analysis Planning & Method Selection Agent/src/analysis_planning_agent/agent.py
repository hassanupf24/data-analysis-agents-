"""
Analysis Planning and Method Selection Agent.

Main agent class that orchestrates objective classification, dataset assessment,
method recommendation, and report generation.
"""

import logging
import time
import pandas as pd
from typing import Dict, Any, Optional, List
from datetime import datetime

from .schemas import (
    AnalysisPlanningInput,
    AnalysisPlanningReport,
    ObjectiveCategory,
    ObjectiveClassification,
    DatasetAssessment,
    MethodRecommendation,
    MethodExclusion,
    PreconditionItem,
    PreconditionStatus,
    DataGap,
    ReportMetadata,
    SeverityLevel,
    UserConstraints
)
from .objective_classifier import ObjectiveClassifier
from .dataset_assessor import DatasetAssessor
from .method_recommender import MethodRecommender
from .utils import setup_logging, validate_input_data, generate_summary

logger = setup_logging(__name__)


class AnalysisPlanningAgent:
    """
    Analysis Planning and Method Selection Agent.
    
    Recommends appropriate analytical methods before execution by:
    1. Classifying the analytical objective
    2. Assessing dataset suitability
    3. Recommending valid methods with justification
    4. Explicitly ruling out invalid methods
    5. Identifying data gaps and prerequisites
    
    IMPORTANT: This agent does NOT execute any analysis.
    It only provides planning and recommendations.
    
    Example:
        ```python
        agent = AnalysisPlanningAgent()
        result = agent.run({
            "objective_description": "Compare customer satisfaction between regions",
            "data": [{"region": "A", "satisfaction": 4.2}, ...],
            "target_column": "satisfaction",
            "group_columns": ["region"]
        })
        ```
    """
    
    VERSION = "1.0.0"
    
    def __init__(self, log_level: int = logging.INFO):
        """
        Initialize the Analysis Planning Agent.
        
        Args:
            log_level: Logging level (default: INFO)
        """
        self.logger = setup_logging(self.__class__.__name__, level=log_level)
        self.classifier = ObjectiveClassifier()
        self.assessor = DatasetAssessor()
        self.recommender = MethodRecommender()
        
        self.logger.info(f"AnalysisPlanningAgent v{self.VERSION} initialized")
    
    def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main entry point for the agent.
        
        Args:
            input_data: Dictionary matching AnalysisPlanningInput schema
        
        Returns:
            Dictionary matching AnalysisPlanningReport schema
        
        Raises:
            ValueError: If input validation fails
        """
        start_time = time.time()
        warnings = []
        limitations = [
            "Objective classification from text is heuristic and may require confirmation",
            "Sample size thresholds are guidelines, not absolute rules",
            "Full assumption testing requires dedicated statistical diagnostics",
            "Some complex designs (mixed-effects, SEM) are not covered"
        ]
        
        # ========================================
        # STEP 1: Validate and Parse Input
        # ========================================
        self.logger.info("Step 1: Validating input...")
        
        try:
            payload = AnalysisPlanningInput(**input_data)
        except Exception as e:
            self.logger.error(f"Input validation failed: {str(e)}")
            raise ValueError(f"Input validation failed: {str(e)}")
        
        # Check that objective is specified
        if payload.objective_description is None and payload.objective_type is None:
            raise ValueError("Either objective_description or objective_type must be provided")
        
        # Convert data to DataFrame
        df = pd.DataFrame(payload.data)
        self.logger.info(f"Loaded data with shape {df.shape}")
        
        # ========================================
        # STEP 2: Assess Dataset
        # ========================================
        self.logger.info("Step 2: Assessing dataset...")
        
        assessment = self.assessor.assess(
            df=df,
            target_column=payload.target_column,
            group_columns=payload.group_columns,
            feature_columns=payload.feature_columns
        )
        
        # Extract profiles
        target_profile = self.assessor.get_target_profile(assessment)
        group_profiles = self.assessor.get_group_profiles(assessment)
        feature_profiles = self.assessor.get_feature_profiles(assessment)
        
        # Get group count and sizes
        group_count = None
        group_sizes = {}
        if payload.group_columns:
            group_count = self.assessor.get_group_count(df, payload.group_columns)
            group_sizes = self.assessor.get_group_sizes(df, payload.group_columns)
        
        self.logger.info(f"Dataset: {assessment.n_rows} rows, {assessment.n_columns} columns")
        self.logger.info(f"Size category: {assessment.size_category}")
        if group_count:
            self.logger.info(f"Groups: {group_count}")
        
        # ========================================
        # STEP 3: Classify Objective
        # ========================================
        self.logger.info("Step 3: Classifying objective...")
        
        objective = self.classifier.classify(
            objective_description=payload.objective_description,
            explicit_type=payload.objective_type,
            has_target=target_profile is not None,
            has_groups=len(group_profiles) > 0,
            has_features=len(feature_profiles) > 0,
            has_datetime=payload.datetime_column is not None,
            target_type=target_profile.inferred_type if target_profile else None,
            group_count=group_count,
            n_features=len(feature_profiles)
        )
        
        self.logger.info(f"Classified objective: {objective.primary_category.value} (confidence: {objective.confidence.value})")
        
        if objective.clarification_needed:
            warnings.append(
                f"Objective classification confidence is low. "
                f"Consider alternatives: {', '.join(objective.alternative_interpretations)}"
            )
        
        # ========================================
        # STEP 4: Generate Recommendations
        # ========================================
        self.logger.info("Step 4: Generating method recommendations...")
        
        recommendations, exclusions = self.recommender.recommend(
            objective=objective,
            assessment=assessment,
            target_profile=target_profile,
            group_profiles=group_profiles,
            feature_profiles=feature_profiles,
            group_count=group_count,
            group_sizes=group_sizes,
            constraints=payload.constraints
        )
        
        self.logger.info(f"Generated {len(recommendations)} recommendation(s)")
        self.logger.info(f"Generated {len(exclusions)} exclusion(s)")
        
        # ========================================
        # STEP 5: Generate Preconditions Checklist
        # ========================================
        self.logger.info("Step 5: Generating preconditions checklist...")
        
        preconditions = self._generate_preconditions(
            assessment=assessment,
            recommendations=recommendations,
            target_profile=target_profile,
            group_count=group_count
        )
        
        # ========================================
        # STEP 6: Identify Data Gaps
        # ========================================
        self.logger.info("Step 6: Identifying data gaps...")
        
        data_gaps = self._identify_data_gaps(
            assessment=assessment,
            recommendations=recommendations,
            exclusions=exclusions,
            target_profile=target_profile,
            payload=payload
        )
        
        # ========================================
        # STEP 7: Generate Summary and Report
        # ========================================
        self.logger.info("Step 7: Generating final report...")
        
        top_method = recommendations[0].method_name if recommendations else None
        summary = generate_summary(
            objective_category=objective.primary_category.value,
            n_recommendations=len(recommendations),
            n_exclusions=len(exclusions),
            top_method=top_method,
            data_gaps=len(data_gaps)
        )
        
        execution_time = int((time.time() - start_time) * 1000)
        
        report = AnalysisPlanningReport(
            classified_objective=objective,
            dataset_assessment=assessment,
            recommended_methods=recommendations,
            excluded_methods=exclusions,
            preconditions_checklist=preconditions,
            data_gaps=data_gaps,
            summary=summary,
            metadata=ReportMetadata(
                agent_version=self.VERSION,
                generated_at=datetime.now().astimezone().isoformat(),
                execution_time_ms=execution_time,
                warnings=warnings,
                limitations=limitations
            )
        )
        
        self.logger.info(f"Report generated in {execution_time}ms")
        
        return report.model_dump()
    
    def _generate_preconditions(
        self,
        assessment: DatasetAssessment,
        recommendations: List[MethodRecommendation],
        target_profile: Optional[Any],
        group_count: Optional[int]
    ) -> List[PreconditionItem]:
        """Generate the preconditions checklist."""
        items = []
        
        # Sample size precondition
        size_status = PreconditionStatus.MET if assessment.size_category != "small" else PreconditionStatus.NOT_MET
        items.append(PreconditionItem(
            category="sample_size",
            item=f"Adequate sample size (n={assessment.n_rows})",
            status=size_status,
            required_for=[r.method_id for r in recommendations],
            action_if_not_met="Consider collecting more data or using methods robust to small samples"
        ))
        
        # Missing data precondition
        missing_status = PreconditionStatus.MET if assessment.complete_case_pct > 80 else PreconditionStatus.NOT_MET
        items.append(PreconditionItem(
            category="data_quality",
            item=f"Low missing data ({100 - assessment.complete_case_pct:.1f}% missing)",
            status=missing_status,
            required_for=[r.method_id for r in recommendations],
            action_if_not_met="Address missing data through imputation or complete-case analysis"
        ))
        
        # Target variable precondition if applicable
        if target_profile:
            items.append(PreconditionItem(
                category="variable_specification",
                item=f"Target variable specified: {target_profile.name}",
                status=PreconditionStatus.MET,
                required_for=[r.method_id for r in recommendations if r.category != ObjectiveCategory.EXPLORATORY]
            ))
        
        # Assumption testing precondition
        for rec in recommendations[:3]:  # Top 3 recommendations
            if rec.assumptions:
                items.append(PreconditionItem(
                    category="assumptions",
                    item=f"Verify assumptions for {rec.method_name}: {', '.join(rec.assumptions[:2])}",
                    status=PreconditionStatus.UNCERTAIN,
                    required_for=[rec.method_id],
                    action_if_not_met="Run Statistical Assumption Checker Agent before proceeding"
                ))
        
        return items
    
    def _identify_data_gaps(
        self,
        assessment: DatasetAssessment,
        recommendations: List[MethodRecommendation],
        exclusions: List[MethodExclusion],
        target_profile: Optional[Any],
        payload: AnalysisPlanningInput
    ) -> List[DataGap]:
        """Identify gaps that may impact analysis."""
        gaps = []
        gap_counter = 1
        
        # Check for missing target
        if payload.target_column and target_profile is None:
            gaps.append(DataGap(
                gap_id=f"gap_{gap_counter}",
                description=f"Specified target column '{payload.target_column}' not found in data",
                severity=SeverityLevel.CRITICAL,
                affected_methods=[r.method_id for r in recommendations],
                remediation="Verify target column name matches data",
                can_proceed_anyway=False
            ))
            gap_counter += 1
        
        # Check for high missingness
        for profile in assessment.column_profiles:
            if profile.missing_pct > 30:
                gaps.append(DataGap(
                    gap_id=f"gap_{gap_counter}",
                    description=f"High missingness in '{profile.name}' ({profile.missing_pct:.1f}%)",
                    severity=SeverityLevel.WARNING,
                    affected_methods=[r.method_id for r in recommendations],
                    remediation="Consider imputation or excluding this variable",
                    can_proceed_anyway=True
                ))
                gap_counter += 1
        
        # Check for small groups
        if payload.group_columns:
            for profile in assessment.column_profiles:
                if profile.is_group and profile.n_unique > 0:
                    avg_group_size = assessment.n_rows / profile.n_unique
                    if avg_group_size < 10:
                        gaps.append(DataGap(
                            gap_id=f"gap_{gap_counter}",
                            description=f"Small average group size ({avg_group_size:.1f}) in '{profile.name}'",
                            severity=SeverityLevel.WARNING,
                            affected_methods=[r.method_id for r in recommendations],
                            remediation="Consider combining groups or collecting more data",
                            can_proceed_anyway=True
                        ))
                        gap_counter += 1
        
        # Check if no methods recommended
        if not recommendations:
            gaps.append(DataGap(
                gap_id=f"gap_{gap_counter}",
                description="No suitable methods found for current data and objective",
                severity=SeverityLevel.CRITICAL,
                affected_methods=[],
                remediation="Review objective specification or address data issues listed in exclusions",
                can_proceed_anyway=False
            ))
            gap_counter += 1
        
        # Check for assumption verification needs
        assumption_heavy = [r for r in recommendations if len(r.assumptions) >= 3]
        if assumption_heavy:
            gaps.append(DataGap(
                gap_id=f"gap_{gap_counter}",
                description="Multiple methods require assumption verification before use",
                severity=SeverityLevel.INFO,
                affected_methods=[r.method_id for r in assumption_heavy],
                remediation="Run Statistical Assumption Checker Agent on recommended methods",
                can_proceed_anyway=True
            ))
            gap_counter += 1
        
        return gaps


# Convenience function for direct usage
def analyze_and_plan(
    data: List[Dict[str, Any]],
    objective: str,
    target_column: Optional[str] = None,
    group_columns: Optional[List[str]] = None,
    feature_columns: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Convenience function to run analysis planning.
    
    Args:
        data: Dataset as list of records
        objective: Description of analytical objective
        target_column: Optional target variable name
        group_columns: Optional grouping variable names
        feature_columns: Optional feature variable names
    
    Returns:
        Planning report as dictionary
    """
    agent = AnalysisPlanningAgent()
    return agent.run({
        "objective_description": objective,
        "data": data,
        "target_column": target_column,
        "group_columns": group_columns,
        "feature_columns": feature_columns
    })
