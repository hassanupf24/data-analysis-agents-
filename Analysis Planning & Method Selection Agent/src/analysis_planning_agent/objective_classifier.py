"""
Objective Classifier for the Analysis Planning Agent.

Classifies analytical objectives from user descriptions and context.
Uses a deterministic rule-based approach with no ML/LLM components.
"""

import re
from typing import List, Optional, Tuple, Dict
from collections import Counter

from .schemas import (
    ObjectiveCategory,
    ObjectiveClassification,
    ConfidenceLevel,
    VariableType
)
from .knowledge_base import OBJECTIVE_KEYWORDS


class ObjectiveClassifier:
    """
    Classifies user analytical objectives into formal categories.
    
    Uses three sources of evidence:
    1. Keyword matching from objective description
    2. Structural inference from column specifications
    3. Variable type analysis
    
    Combines evidence to produce a classification with confidence level.
    """
    
    def __init__(self):
        self._compile_patterns()
    
    def _compile_patterns(self) -> None:
        """Pre-compile regex patterns for efficiency."""
        self.keyword_patterns = {}
        for category, keywords in OBJECTIVE_KEYWORDS.items():
            # Create pattern that matches any keyword as whole word
            pattern = r'\b(' + '|'.join(re.escape(kw) for kw in keywords) + r')\b'
            self.keyword_patterns[category] = re.compile(pattern, re.IGNORECASE)
    
    def classify(
        self,
        objective_description: Optional[str],
        explicit_type: Optional[ObjectiveCategory],
        has_target: bool,
        has_groups: bool,
        has_features: bool,
        has_datetime: bool,
        target_type: Optional[VariableType],
        group_count: Optional[int],
        n_features: int
    ) -> ObjectiveClassification:
        """
        Classify the analytical objective.
        
        Args:
            objective_description: Free-text description of the goal
            explicit_type: User-specified category (takes precedence)
            has_target: Whether a target variable is specified
            has_groups: Whether grouping variables are specified
            has_features: Whether feature variables are specified
            has_datetime: Whether a datetime column is specified
            target_type: Inferred type of target variable
            group_count: Number of unique groups
            n_features: Number of feature columns
        
        Returns:
            ObjectiveClassification with category, confidence, and explanation
        """
        # If user explicitly specified, use that with high confidence
        if explicit_type is not None:
            return ObjectiveClassification(
                primary_category=explicit_type,
                subtype=None,
                confidence=ConfidenceLevel.HIGH,
                inferred_from="User explicitly specified objective type",
                alternative_interpretations=[],
                clarification_needed=False
            )
        
        # Gather evidence from all sources
        text_evidence = self._analyze_text(objective_description) if objective_description else {}
        struct_evidence = self._analyze_structure(
            has_target, has_groups, has_features, has_datetime,
            target_type, group_count, n_features
        )
        
        # Combine evidence
        combined_scores = self._combine_evidence(text_evidence, struct_evidence)
        
        # Select best category
        if not combined_scores:
            # Default to exploratory if no evidence
            return ObjectiveClassification(
                primary_category=ObjectiveCategory.EXPLORATORY,
                subtype=None,
                confidence=ConfidenceLevel.LOW,
                inferred_from="No clear objective indicators; defaulting to exploratory",
                alternative_interpretations=["descriptive", "associational"],
                clarification_needed=True
            )
        
        # Sort by score
        sorted_categories = sorted(combined_scores.items(), key=lambda x: x[1], reverse=True)
        best_category, best_score = sorted_categories[0]
        
        # Determine confidence based on score and margin
        confidence, clarification = self._assess_confidence(sorted_categories)
        
        # Get subtype if applicable
        subtype = self._determine_subtype(best_category, target_type, group_count, n_features)
        
        # Build explanation
        explanation_parts = []
        if objective_description:
            explanation_parts.append(f"Text analysis suggests {best_category.value}")
        if struct_evidence:
            explanation_parts.append(f"Data structure indicates {best_category.value}")
        inferred_from = "; ".join(explanation_parts) if explanation_parts else "Combined evidence"
        
        # Get alternatives
        alternatives = [cat.value for cat, score in sorted_categories[1:4] if score > 0]
        
        return ObjectiveClassification(
            primary_category=best_category,
            subtype=subtype,
            confidence=confidence,
            inferred_from=inferred_from,
            alternative_interpretations=alternatives,
            clarification_needed=clarification
        )
    
    def _analyze_text(self, text: str) -> Dict[ObjectiveCategory, float]:
        """
        Analyze objective description text for category keywords.
        
        Returns:
            Dictionary of category -> match score
        """
        scores = {}
        text_lower = text.lower()
        
        for category, pattern in self.keyword_patterns.items():
            matches = pattern.findall(text_lower)
            if matches:
                # Score based on number and specificity of matches
                scores[category] = len(matches) * 1.0
        
        # Normalize scores
        total = sum(scores.values()) if scores else 1
        return {cat: score / total for cat, score in scores.items()}
    
    def _analyze_structure(
        self,
        has_target: bool,
        has_groups: bool,
        has_features: bool,
        has_datetime: bool,
        target_type: Optional[VariableType],
        group_count: Optional[int],
        n_features: int
    ) -> Dict[ObjectiveCategory, float]:
        """
        Infer objective from data structure specifications.
        
        Returns:
            Dictionary of category -> likelihood score
        """
        scores = Counter()
        
        # Time series indicators
        if has_datetime:
            scores[ObjectiveCategory.TIME_SERIES] += 2.0
        
        # Comparative indicators
        if has_groups:
            scores[ObjectiveCategory.COMPARATIVE] += 2.0
            if group_count == 2:
                scores[ObjectiveCategory.COMPARATIVE] += 1.0  # Classic two-group comparison
        
        # Predictive indicators
        if has_target and has_features:
            scores[ObjectiveCategory.PREDICTIVE] += 2.0
            if target_type == VariableType.BINARY:
                scores[ObjectiveCategory.PREDICTIVE] += 0.5  # Classification context
            elif target_type == VariableType.CONTINUOUS:
                scores[ObjectiveCategory.PREDICTIVE] += 0.5  # Regression context
        
        # Associational indicators
        if has_target and has_features and n_features == 1 and not has_groups:
            scores[ObjectiveCategory.ASSOCIATIONAL] += 1.5  # Single relationship
        
        # Exploratory indicators
        if not has_target and has_features and n_features >= 3:
            scores[ObjectiveCategory.EXPLORATORY] += 2.0  # Unsupervised context
        
        # Descriptive is a baseline
        if has_target and not has_groups and not has_features:
            scores[ObjectiveCategory.DESCRIPTIVE] += 1.0
        
        # Normalize
        total = sum(scores.values()) if scores else 1
        return {cat: score / total for cat, score in scores.items()}
    
    def _combine_evidence(
        self,
        text_evidence: Dict[ObjectiveCategory, float],
        struct_evidence: Dict[ObjectiveCategory, float]
    ) -> Dict[ObjectiveCategory, float]:
        """
        Combine evidence from text and structure analysis.
        
        Text evidence is weighted higher when specific; structure is
        weighted higher when text is vague.
        """
        combined = Counter()
        
        # Weight text evidence
        text_weight = 0.6 if text_evidence else 0.0
        struct_weight = 1.0 - text_weight
        
        for cat, score in text_evidence.items():
            combined[cat] += score * text_weight
        
        for cat, score in struct_evidence.items():
            combined[cat] += score * struct_weight
        
        return dict(combined)
    
    def _assess_confidence(
        self,
        sorted_categories: List[Tuple[ObjectiveCategory, float]]
    ) -> Tuple[ConfidenceLevel, bool]:
        """
        Assess confidence in classification based on score distribution.
        
        Returns:
            (confidence level, whether clarification is needed)
        """
        if len(sorted_categories) == 0:
            return ConfidenceLevel.LOW, True
        
        if len(sorted_categories) == 1:
            return ConfidenceLevel.MEDIUM, False
        
        best_score = sorted_categories[0][1]
        second_score = sorted_categories[1][1]
        
        # Clear winner
        if best_score > 0.5 and best_score > second_score * 2:
            return ConfidenceLevel.HIGH, False
        
        # Moderate separation
        if best_score > second_score * 1.5:
            return ConfidenceLevel.MEDIUM, False
        
        # Close competition
        return ConfidenceLevel.LOW, True
    
    def _determine_subtype(
        self,
        category: ObjectiveCategory,
        target_type: Optional[VariableType],
        group_count: Optional[int],
        n_features: int
    ) -> Optional[str]:
        """Determine subtype within a category based on specifics."""
        
        if category == ObjectiveCategory.COMPARATIVE:
            if group_count == 2:
                return "two_group_independent"
            elif group_count and group_count > 2:
                return "multi_group"
        
        elif category == ObjectiveCategory.PREDICTIVE:
            if target_type == VariableType.BINARY:
                return "classification_binary"
            elif target_type in {VariableType.NOMINAL}:
                return "classification_multiclass"
            elif target_type in {VariableType.CONTINUOUS, VariableType.DISCRETE}:
                return "regression_continuous"
        
        elif category == ObjectiveCategory.EXPLORATORY:
            if n_features >= 5:
                return "dimensionality_reduction"
            else:
                return "clustering"
        
        return None
