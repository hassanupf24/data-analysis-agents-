"""
Method Recommender for the Analysis Planning Agent.

Core recommendation logic that evaluates method suitability,
generates ranked recommendations, and produces explicit exclusions.
"""

import logging
from typing import List, Optional, Dict, Any, Tuple, Set
from collections import defaultdict

from .schemas import (
    ObjectiveCategory,
    ObjectiveClassification,
    DatasetAssessment,
    ColumnProfile,
    VariableType,
    MethodRecommendation,
    MethodExclusion,
    Prerequisite,
    PreconditionStatus,
    SeverityLevel,
    UserConstraints
)
from .knowledge_base import (
    MethodDefinition,
    METHOD_REGISTRY,
    get_methods_by_category,
    get_method,
    get_parametric_alternatives
)

logger = logging.getLogger(__name__)


class MethodRecommender:
    """
    Recommends analytical methods based on objective, data, and constraints.
    
    Uses a multi-stage filtering and scoring approach:
    1. Filter by objective category
    2. Filter by variable type compatibility
    3. Filter by sample size requirements
    4. Score by multiple criteria
    5. Generate exclusions with explanations
    """
    
    # Scoring weights
    WEIGHT_SAMPLE_SIZE = 25
    WEIGHT_VARIABLE_MATCH = 25
    WEIGHT_ASSUMPTIONS = 25
    WEIGHT_INTERPRETABILITY = 15
    WEIGHT_ROBUSTNESS = 10
    
    def __init__(self):
        self.exclusion_reasons = []
    
    def recommend(
        self,
        objective: ObjectiveClassification,
        assessment: DatasetAssessment,
        target_profile: Optional[ColumnProfile],
        group_profiles: List[ColumnProfile],
        feature_profiles: List[ColumnProfile],
        group_count: Optional[int],
        group_sizes: Dict[Any, int],
        constraints: UserConstraints
    ) -> Tuple[List[MethodRecommendation], List[MethodExclusion]]:
        """
        Generate method recommendations and exclusions.
        
        Returns:
            Tuple of (recommendations, exclusions)
        """
        recommendations = []
        exclusions = []
        
        # Get candidate methods for this objective
        candidates = self._get_candidates(objective.primary_category)
        
        # Apply constraint filtering
        candidates = self._apply_constraints(candidates, constraints)
        
        # Evaluate each candidate
        for method in candidates:
            result = self._evaluate_method(
                method=method,
                assessment=assessment,
                target_profile=target_profile,
                group_profiles=group_profiles,
                feature_profiles=feature_profiles,
                group_count=group_count,
                group_sizes=group_sizes,
                constraints=constraints
            )
            
            if result["is_valid"]:
                recommendations.append(result["recommendation"])
            else:
                exclusions.append(result["exclusion"])
        
        # Sort recommendations by score
        recommendations.sort(key=lambda r: r.suitability_score, reverse=True)
        
        # Assign ranks
        for i, rec in enumerate(recommendations):
            rec.rank = i + 1
        
        # Add alternative relationships
        recommendations = self._add_alternative_info(recommendations, exclusions)
        
        return recommendations, exclusions
    
    def _get_candidates(self, category: ObjectiveCategory) -> List[MethodDefinition]:
        """Get all candidate methods for the objective category."""
        return get_methods_by_category(category)
    
    def _apply_constraints(
        self,
        candidates: List[MethodDefinition],
        constraints: UserConstraints
    ) -> List[MethodDefinition]:
        """Filter candidates based on user constraints."""
        filtered = candidates
        
        # Exclude user-specified methods
        if constraints.excluded_methods:
            filtered = [m for m in filtered if m.method_id not in constraints.excluded_methods]
        
        # Interpretability filter
        if constraints.require_interpretability:
            filtered = [m for m in filtered if m.interpretability in {"high", "medium"}]
        
        # Parametric filter
        if constraints.require_parametric is not None:
            filtered = [m for m in filtered if m.parametric == constraints.require_parametric]
        
        # Complexity filter
        if constraints.max_complexity:
            complexity_order = {"low": 0, "medium": 1, "high": 2}
            max_level = complexity_order.get(constraints.max_complexity, 2)
            filtered = [m for m in filtered if complexity_order.get(m.complexity, 0) <= max_level]
        
        return filtered
    
    def _evaluate_method(
        self,
        method: MethodDefinition,
        assessment: DatasetAssessment,
        target_profile: Optional[ColumnProfile],
        group_profiles: List[ColumnProfile],
        feature_profiles: List[ColumnProfile],
        group_count: Optional[int],
        group_sizes: Dict[Any, int],
        constraints: UserConstraints
    ) -> Dict[str, Any]:
        """
        Evaluate a single method for the given data context.
        
        Returns a dictionary with either a recommendation or exclusion.
        """
        prerequisites_met = []
        prerequisites_missing = []
        exclusion_reasons = []
        
        n_samples = assessment.n_rows
        n_features = len(feature_profiles)
        
        # ========================================
        # CHECK: Target variable requirements
        # ========================================
        if method.requires_target:
            if target_profile is None:
                exclusion_reasons.append("Requires target variable but none specified")
            else:
                # Check target type compatibility
                if method.target_types:
                    if target_profile.inferred_type in method.target_types:
                        prerequisites_met.append(Prerequisite(
                            id="target_type",
                            description=f"Target type ({target_profile.inferred_type.value}) is compatible",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        exclusion_reasons.append(
                            f"Target type '{target_profile.inferred_type.value}' not compatible. "
                            f"Requires: {', '.join(t.value for t in method.target_types)}"
                        )
        
        # ========================================
        # CHECK: Group requirements
        # ========================================
        if method.requires_groups:
            if not group_profiles:
                exclusion_reasons.append("Requires grouping variable but none specified")
            else:
                # Check group count
                if method.group_count is not None:
                    if group_count == method.group_count:
                        prerequisites_met.append(Prerequisite(
                            id="group_count",
                            description=f"Exactly {method.group_count} groups as required",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        exclusion_reasons.append(
                            f"Requires exactly {method.group_count} groups, found {group_count}"
                        )
                else:
                    # Method accepts any number of groups
                    if group_count and group_count >= 2:
                        prerequisites_met.append(Prerequisite(
                            id="group_count",
                            description=f"{group_count} groups available",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        exclusion_reasons.append("Requires at least 2 groups for comparison")
                
                # Check per-group sample sizes
                if group_sizes:
                    min_group_size = min(group_sizes.values()) if group_sizes else 0
                    if min_group_size >= method.min_per_group:
                        prerequisites_met.append(Prerequisite(
                            id="group_size",
                            description=f"Minimum group size ({min_group_size}) >= {method.min_per_group}",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        prerequisites_missing.append(Prerequisite(
                            id="group_size",
                            description=f"Minimum group size ({min_group_size}) < recommended ({method.min_per_group})",
                            status=PreconditionStatus.NOT_MET,
                            details="Results may be unreliable with small group sizes"
                        ))
        
        # ========================================
        # CHECK: Feature requirements
        # ========================================
        if method.requires_features:
            if not feature_profiles:
                exclusion_reasons.append("Requires feature variables but none specified")
            else:
                # Check feature count
                if n_features >= method.min_features:
                    if method.max_features is None or n_features <= method.max_features:
                        prerequisites_met.append(Prerequisite(
                            id="feature_count",
                            description=f"Feature count ({n_features}) is within required range",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        exclusion_reasons.append(
                            f"Too many features ({n_features}). Maximum allowed: {method.max_features}"
                        )
                else:
                    exclusion_reasons.append(
                        f"Insufficient features ({n_features}). Minimum required: {method.min_features}"
                    )
                
                # Check feature types
                if method.feature_types:
                    compatible_features = [
                        f for f in feature_profiles 
                        if f.inferred_type in method.feature_types
                    ]
                    if len(compatible_features) >= method.min_features:
                        prerequisites_met.append(Prerequisite(
                            id="feature_types",
                            description=f"{len(compatible_features)} features have compatible types",
                            status=PreconditionStatus.MET
                        ))
                    else:
                        exclusion_reasons.append(
                            f"Only {len(compatible_features)} features have compatible types. "
                            f"Requires types: {', '.join(t.value for t in method.feature_types)}"
                        )
        
        # ========================================
        # CHECK: Datetime requirements
        # ========================================
        if method.requires_datetime:
            has_datetime = any(
                p.inferred_type == VariableType.DATETIME 
                for p in assessment.column_profiles
            )
            if has_datetime:
                prerequisites_met.append(Prerequisite(
                    id="datetime",
                    description="Datetime column available",
                    status=PreconditionStatus.MET
                ))
            else:
                exclusion_reasons.append("Requires datetime column for temporal analysis")
        
        # ========================================
        # CHECK: Sample size
        # ========================================
        if n_samples >= method.min_sample_size:
            if n_samples >= method.recommended_sample_size:
                prerequisites_met.append(Prerequisite(
                    id="sample_size",
                    description=f"Sample size ({n_samples}) meets recommended minimum ({method.recommended_sample_size})",
                    status=PreconditionStatus.MET
                ))
            else:
                prerequisites_missing.append(Prerequisite(
                    id="sample_size",
                    description=f"Sample size ({n_samples}) below recommended ({method.recommended_sample_size}) but above minimum",
                    status=PreconditionStatus.NOT_MET,
                    details="Results may have reduced power"
                ))
        else:
            exclusion_reasons.append(
                f"Insufficient sample size ({n_samples}). Minimum required: {method.min_sample_size}"
            )
        
        # ========================================
        # DECISION: Valid or Excluded
        # ========================================
        if exclusion_reasons:
            # Method is excluded
            alternative = None
            if method.alternatives:
                alternative = method.alternatives[0]
            
            could_be_valid = None
            if "sample size" in exclusion_reasons[0].lower():
                could_be_valid = "Collect more data to meet minimum sample size requirements"
            elif "target type" in exclusion_reasons[0].lower():
                could_be_valid = "Transform target variable to compatible type"
            
            return {
                "is_valid": False,
                "exclusion": MethodExclusion(
                    method_id=method.method_id,
                    method_name=method.name,
                    category=method.category,
                    reason="; ".join(exclusion_reasons),
                    severity=SeverityLevel.CRITICAL,
                    could_be_valid_if=could_be_valid,
                    recommended_alternative=alternative
                )
            }
        
        # Method is valid - calculate suitability score
        score = self._calculate_score(
            method=method,
            n_samples=n_samples,
            prerequisites_met=prerequisites_met,
            prerequisites_missing=prerequisites_missing,
            assessment=assessment,
            constraints=constraints
        )
        
        # Generate justification
        justification = self._generate_justification(
            method=method,
            score=score,
            prerequisites_met=prerequisites_met,
            prerequisites_missing=prerequisites_missing,
            n_samples=n_samples
        )
        
        # Generate trade-offs
        trade_offs = self._generate_trade_offs(method)
        
        return {
            "is_valid": True,
            "recommendation": MethodRecommendation(
                rank=1,  # Placeholder, will be updated after sorting
                method_id=method.method_id,
                method_name=method.name,
                category=method.category,
                suitability_score=score,
                justification=justification,
                prerequisites_met=prerequisites_met,
                prerequisites_missing=prerequisites_missing,
                assumptions=method.assumptions,
                interpretation_guidance=method.interpretation_template,
                alternative_to=None,  # Will be set later
                trade_offs=trade_offs
            )
        }
    
    def _calculate_score(
        self,
        method: MethodDefinition,
        n_samples: int,
        prerequisites_met: List[Prerequisite],
        prerequisites_missing: List[Prerequisite],
        assessment: DatasetAssessment,
        constraints: UserConstraints
    ) -> int:
        """
        Calculate suitability score (0-100) for a method.
        """
        score = 0
        
        # Sample size component (0-25)
        if n_samples >= method.recommended_sample_size:
            score += self.WEIGHT_SAMPLE_SIZE
        elif n_samples >= method.min_sample_size:
            ratio = (n_samples - method.min_sample_size) / (
                method.recommended_sample_size - method.min_sample_size + 1
            )
            score += int(self.WEIGHT_SAMPLE_SIZE * 0.5 + ratio * self.WEIGHT_SAMPLE_SIZE * 0.5)
        
        # Variable match component (0-25)
        total_prereqs = len(prerequisites_met) + len(prerequisites_missing)
        if total_prereqs > 0:
            match_ratio = len(prerequisites_met) / total_prereqs
            score += int(self.WEIGHT_VARIABLE_MATCH * match_ratio)
        else:
            score += self.WEIGHT_VARIABLE_MATCH  # No specific requirements
        
        # Assumptions component (0-25)
        # Without actually running tests, we give partial credit
        # More assumptions = higher risk = lower default score
        n_assumptions = len(method.assumptions)
        if n_assumptions == 0:
            score += self.WEIGHT_ASSUMPTIONS
        elif n_assumptions <= 2:
            score += int(self.WEIGHT_ASSUMPTIONS * 0.8)
        elif n_assumptions <= 4:
            score += int(self.WEIGHT_ASSUMPTIONS * 0.6)
        else:
            score += int(self.WEIGHT_ASSUMPTIONS * 0.4)
        
        # Interpretability component (0-15)
        interp_scores = {"high": 1.0, "medium": 0.6, "low": 0.3}
        score += int(self.WEIGHT_INTERPRETABILITY * interp_scores.get(method.interpretability, 0.5))
        
        # Robustness component (0-10)
        robustness_map = {"high": 1.0, "medium": 0.6, "low": 0.3}
        robustness = robustness_map.get(method.robustness_to_outliers, 0.5)
        score += int(self.WEIGHT_ROBUSTNESS * robustness)
        
        # Preference bonus
        if constraints.preferred_methods and method.method_id in constraints.preferred_methods:
            score = min(100, score + 10)
        
        return min(100, max(0, score))
    
    def _generate_justification(
        self,
        method: MethodDefinition,
        score: int,
        prerequisites_met: List[Prerequisite],
        prerequisites_missing: List[Prerequisite],
        n_samples: int
    ) -> str:
        """Generate human-readable justification for recommendation."""
        parts = []
        
        # Score summary
        if score >= 80:
            parts.append(f"{method.name} is highly suitable for this analysis")
        elif score >= 60:
            parts.append(f"{method.name} is a reasonable choice for this analysis")
        else:
            parts.append(f"{method.name} may be applicable but with caveats")
        
        # Key strengths
        if method.strengths:
            parts.append(f"Key strengths: {method.strengths[0]}")
        
        # Sample size context
        if n_samples >= method.recommended_sample_size:
            parts.append(f"Sample size (n={n_samples}) is adequate.")
        else:
            parts.append(f"Sample size (n={n_samples}) is below recommended but above minimum.")
        
        # Prerequisites status
        if prerequisites_missing:
            parts.append(f"Note: {len(prerequisites_missing)} prerequisite(s) not fully met - see details.")
        
        return " ".join(parts)
    
    def _generate_trade_offs(self, method: MethodDefinition) -> List[str]:
        """Generate trade-off statements for alternatives."""
        trade_offs = []
        
        for alt_id in method.alternatives:
            alt = get_method(alt_id)
            if alt:
                if method.parametric and not alt.parametric:
                    trade_offs.append(
                        f"vs. {alt.name}: More power if assumptions met, but less robust"
                    )
                elif not method.parametric and alt.parametric:
                    trade_offs.append(
                        f"vs. {alt.name}: More robust but potentially less power"
                    )
                elif method.complexity != alt.complexity:
                    trade_offs.append(
                        f"vs. {alt.name}: Different complexity/interpretability trade-off"
                    )
        
        return trade_offs
    
    def _add_alternative_info(
        self,
        recommendations: List[MethodRecommendation],
        exclusions: List[MethodExclusion]
    ) -> List[MethodRecommendation]:
        """Add information about which excluded methods this is an alternative to."""
        excluded_ids = {e.method_id for e in exclusions}
        
        for rec in recommendations:
            method = get_method(rec.method_id)
            if method:
                # Check if this is an alternative to an excluded method
                for alt_id in method.alternatives:
                    if alt_id in excluded_ids:
                        rec.alternative_to = alt_id
                        break
        
        return recommendations
