"""
Claim Validators Module

Validates claims against evidence and generates assessments.
Distinguishes correlation from causation. Flags issues.
"""

from typing import List, Optional, Tuple
from insight_validation_agent.schemas import (
    ClaimInput,
    ClaimType,
    EvidenceInput,
    EvidenceMapping,
    EvidenceStrength,
    SupportLevel,
    CausalityLevel,
    ConfidenceLevel,
    FlagType,
    ClaimFlag,
    SupportAssessment,
    ValidationConfig,
)
from insight_validation_agent.classifiers import ClaimClassifier


class ClaimValidator:
    """
    Validates individual claims against evidence.
    
    Core responsibilities:
    - Assess strength of support
    - Distinguish correlation from causation
    - Flag unsupported or overstated claims
    - Provide clear rationale
    """
    
    def __init__(self, config: ValidationConfig, classifier: ClaimClassifier):
        """
        Initialize the claim validator.
        
        Args:
            config: Validation configuration
            classifier: Claim classifier instance
        """
        self.config = config
        self.classifier = classifier
    
    def validate(
        self,
        claim: ClaimInput,
        claim_type: ClaimType,
        evidence_strength: EvidenceStrength,
        mappings: List[EvidenceMapping]
    ) -> Tuple[SupportAssessment, List[ClaimFlag]]:
        """
        Validate a claim and produce assessment with flags.
        
        Args:
            claim: The claim to validate
            claim_type: Detected/specified claim type
            evidence_strength: Calculated evidence strength
            mappings: Evidence mappings for this claim
            
        Returns:
            Tuple of (SupportAssessment, list of raised flags)
        """
        flags = []
        
        # Assess support level
        support_level = self._assess_support_level(evidence_strength)
        
        # Assess causality
        causality = self._assess_causality(claim, claim_type, mappings)
        
        # Generate flags
        flags.extend(self._check_unsupported_claim(claim, support_level))
        flags.extend(self._check_overstated_claim(claim, evidence_strength))
        flags.extend(self._check_correlation_causation(claim, claim_type, causality))
        flags.extend(self._check_sample_size(mappings))
        flags.extend(self._check_cherry_picking(claim, evidence_strength))
        
        # Determine confidence in assessment
        confidence = self._assess_confidence(evidence_strength, mappings)
        
        # Build rationale
        rationale = self._build_rationale(
            claim_type, support_level, causality, evidence_strength
        )
        
        # Collect caveats
        caveats = self._collect_caveats(claim_type, evidence_strength, flags)
        
        # Identify alternative interpretations
        alternatives = self._identify_alternatives(claim_type, mappings)
        
        assessment = SupportAssessment(
            support_level=support_level,
            causality_assessment=causality,
            confidence=confidence,
            rationale=rationale,
            caveats=caveats,
            alternative_interpretations=alternatives
        )
        
        return assessment, flags
    
    def _assess_support_level(
        self,
        evidence_strength: EvidenceStrength
    ) -> SupportLevel:
        """
        Determine the support level based on evidence strength.
        
        Args:
            evidence_strength: Calculated evidence strength
            
        Returns:
            SupportLevel enum
        """
        if evidence_strength.total_evidence_pieces == 0:
            return SupportLevel.INSUFFICIENT_EVIDENCE
        
        weight = evidence_strength.overall_weight
        total = evidence_strength.total_evidence_pieces
        supporting = evidence_strength.supporting_evidence
        
        # Strong contradicting evidence
        if weight < -0.5:
            return SupportLevel.CONTRADICTED
        
        # No support or more contradicting than supporting
        if supporting == 0:
            return SupportLevel.UNSUPPORTED
        
        # Calculate support ratio
        if total > 0:
            support_ratio = supporting / total
        else:
            support_ratio = 0
        
        # Determine level based on weight and ratio
        if weight >= 0.7 and support_ratio >= 0.8:
            return SupportLevel.STRONGLY_SUPPORTED
        elif weight >= 0.4 and support_ratio >= 0.6:
            return SupportLevel.MODERATELY_SUPPORTED
        elif weight > 0:
            return SupportLevel.WEAKLY_SUPPORTED
        else:
            return SupportLevel.UNSUPPORTED
    
    def _assess_causality(
        self,
        claim: ClaimInput,
        claim_type: ClaimType,
        mappings: List[EvidenceMapping]
    ) -> CausalityLevel:
        """
        Assess causality claims in the claim.
        
        Args:
            claim: The claim
            claim_type: Detected claim type
            mappings: Evidence mappings
            
        Returns:
            CausalityLevel enum
        """
        # Only assess causality for causal or correlational claims
        if claim_type not in [ClaimType.CAUSAL, ClaimType.CORRELATIONAL]:
            return CausalityLevel.NO_RELATIONSHIP
        
        # Check if claim uses causal language
        uses_causal = self.classifier.check_causation_language(claim)
        
        if not uses_causal and claim_type == ClaimType.CORRELATIONAL:
            # Correlation claim without causal language is fine
            return CausalityLevel.CORRELATION_ONLY
        
        # For causal claims, check if evidence supports causation
        # This requires experimental design or very specific evidence
        has_experimental_evidence = False
        has_correlation_evidence = False
        
        for mapping in mappings:
            if mapping.supports_claim:
                # Check for terms indicating experimental design
                interp = mapping.interpretation.lower()
                if any(term in interp for term in [
                    'randomized', 'controlled', 'experiment', 'rct',
                    'intervention', 'treatment effect'
                ]):
                    has_experimental_evidence = True
                if 'correlation' in interp or 'association' in interp:
                    has_correlation_evidence = True
        
        if has_experimental_evidence:
            return CausalityLevel.ESTABLISHED_CAUSATION
        elif has_correlation_evidence and uses_causal:
            return CausalityLevel.POTENTIAL_CAUSATION
        elif has_correlation_evidence:
            return CausalityLevel.CORRELATION_ONLY
        else:
            return CausalityLevel.UNVERIFIABLE
    
    def _check_unsupported_claim(
        self,
        claim: ClaimInput,
        support_level: SupportLevel
    ) -> List[ClaimFlag]:
        """Check for unsupported claims."""
        flags = []
        
        if support_level in [SupportLevel.UNSUPPORTED, SupportLevel.INSUFFICIENT_EVIDENCE]:
            flags.append(ClaimFlag(
                flag_type=FlagType.UNSUPPORTED_CLAIM,
                severity="error",
                message=f"Claim lacks sufficient evidence support",
                recommendation="Either provide supporting evidence or remove/revise this claim"
            ))
        elif support_level == SupportLevel.WEAKLY_SUPPORTED:
            flags.append(ClaimFlag(
                flag_type=FlagType.UNSUPPORTED_CLAIM,
                severity="warning",
                message=f"Claim has only weak evidence support",
                recommendation="Consider softening the claim language or providing stronger evidence"
            ))
        
        return flags
    
    def _check_overstated_claim(
        self,
        claim: ClaimInput,
        evidence_strength: EvidenceStrength
    ) -> List[ClaimFlag]:
        """Check for overstated claims."""
        flags = []
        
        # Check for overstatement words
        has_overstatement, overstatement_words = self.classifier.detect_overstatement_risk(claim)
        
        if has_overstatement:
            # Absolute language ('all', 'always', 'never', etc.) is almost never
            # fully justified by statistical evidence, flag it regardless of support
            absolute_words = {'all', 'always', 'never', 'none', 'every', 'completely', 
                            'absolutely', 'definitely', 'certainly'}
            uses_absolute = any(w in absolute_words for w in overstatement_words)
            
            if uses_absolute:
                flags.append(ClaimFlag(
                    flag_type=FlagType.OVERSTATED_CLAIM,
                    severity="warning",
                    message=f"Claim uses absolute language ({', '.join(overstatement_words)}) "
                            f"which is rarely justified by statistical evidence",
                    recommendation="Use more measured language such as 'most', 'typically', 'often'"
                ))
            elif evidence_strength.overall_weight < 0.7:
                # Non-absolute overstatement language with weak support
                flags.append(ClaimFlag(
                    flag_type=FlagType.OVERSTATED_CLAIM,
                    severity="warning",
                    message=f"Claim uses strong language ({', '.join(overstatement_words)}) "
                            f"but evidence support is not proportionally strong",
                    recommendation="Use more measured language that reflects the strength of evidence"
                ))
        
        return flags
    
    def _check_correlation_causation(
        self,
        claim: ClaimInput,
        claim_type: ClaimType,
        causality: CausalityLevel
    ) -> List[ClaimFlag]:
        """Check for correlation-as-causation errors."""
        flags = []
        
        # If claim implies causation but evidence only shows correlation
        if (claim_type == ClaimType.CAUSAL and 
            causality in [CausalityLevel.CORRELATION_ONLY, CausalityLevel.POTENTIAL_CAUSATION]):
            
            severity = "error" if causality == CausalityLevel.CORRELATION_ONLY else "warning"
            
            flags.append(ClaimFlag(
                flag_type=FlagType.CORRELATION_AS_CAUSATION,
                severity=severity,
                message="Claim implies causation but evidence only demonstrates correlation",
                recommendation="Reword to reflect associational relationship, or provide "
                              "experimental evidence supporting causal mechanism"
            ))
        
        return flags
    
    def _check_sample_size(
        self,
        mappings: List[EvidenceMapping]
    ) -> List[ClaimFlag]:
        """Check for sample size concerns in evidence."""
        flags = []
        
        # This would check the underlying evidence for sample size
        # For now, we note this as a limitation without direct data access
        
        return flags
    
    def _check_cherry_picking(
        self,
        claim: ClaimInput,
        evidence_strength: EvidenceStrength
    ) -> List[ClaimFlag]:
        """Check for potential cherry-picking indicators."""
        flags = []
        
        # If there's significant contradicting evidence but claim ignores it
        if (evidence_strength.contradicting_evidence > 0 and 
            evidence_strength.supporting_evidence > 0):
            
            contradict_ratio = (evidence_strength.contradicting_evidence / 
                               evidence_strength.total_evidence_pieces)
            
            if contradict_ratio >= 0.3:
                flags.append(ClaimFlag(
                    flag_type=FlagType.CHERRY_PICKING,
                    severity="warning",
                    message=f"{evidence_strength.contradicting_evidence} of "
                            f"{evidence_strength.total_evidence_pieces} evidence pieces "
                            f"contradict this claim",
                    recommendation="Address contradicting evidence in the claim or analysis"
                ))
        
        return flags
    
    def _assess_confidence(
        self,
        evidence_strength: EvidenceStrength,
        mappings: List[EvidenceMapping]
    ) -> ConfidenceLevel:
        """
        Assess confidence in the validation assessment.
        
        Args:
            evidence_strength: Calculated evidence strength
            mappings: Evidence mappings
            
        Returns:
            ConfidenceLevel enum
        """
        if evidence_strength.total_evidence_pieces == 0:
            return ConfidenceLevel.UNABLE
        
        # High confidence: multiple high-relevance evidence, clear direction
        high_relevance = sum(1 for m in mappings if m.relevance_score >= 0.7)
        
        if high_relevance >= 2 and abs(evidence_strength.overall_weight) >= 0.6:
            return ConfidenceLevel.HIGH
        elif evidence_strength.total_evidence_pieces >= 1 and abs(evidence_strength.overall_weight) >= 0.3:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _build_rationale(
        self,
        claim_type: ClaimType,
        support_level: SupportLevel,
        causality: CausalityLevel,
        evidence_strength: EvidenceStrength
    ) -> str:
        """Build human-readable rationale for the assessment."""
        parts = []
        
        # Describe claim type
        parts.append(f"This is a {claim_type.value} claim.")
        
        # Describe evidence situation
        if evidence_strength.total_evidence_pieces == 0:
            parts.append("No evidence was mapped to this claim.")
        else:
            parts.append(
                f"{evidence_strength.supporting_evidence} of "
                f"{evidence_strength.total_evidence_pieces} evidence pieces "
                f"support this claim."
            )
            
            if evidence_strength.strongest_support:
                parts.append(f"Strongest support: {evidence_strength.strongest_support}")
            if evidence_strength.strongest_contradiction:
                parts.append(f"Strongest contradiction: {evidence_strength.strongest_contradiction}")
        
        # Describe support level
        support_descriptions = {
            SupportLevel.STRONGLY_SUPPORTED: "The claim is strongly supported by evidence.",
            SupportLevel.MODERATELY_SUPPORTED: "The claim has moderate evidence support.",
            SupportLevel.WEAKLY_SUPPORTED: "The claim has only weak evidence support.",
            SupportLevel.UNSUPPORTED: "The claim lacks adequate evidence support.",
            SupportLevel.CONTRADICTED: "Available evidence contradicts this claim.",
            SupportLevel.INSUFFICIENT_EVIDENCE: "Insufficient evidence to assess this claim."
        }
        parts.append(support_descriptions.get(support_level, ""))
        
        # Describe causality if relevant
        if causality != CausalityLevel.NO_RELATIONSHIP:
            causality_descriptions = {
                CausalityLevel.CORRELATION_ONLY: 
                    "Evidence establishes correlation only, not causation.",
                CausalityLevel.POTENTIAL_CAUSATION: 
                    "Some evidence suggests causation but is not conclusive.",
                CausalityLevel.ESTABLISHED_CAUSATION: 
                    "Evidence from controlled studies supports causal relationship.",
                CausalityLevel.UNVERIFIABLE: 
                    "Causality cannot be verified with available evidence."
            }
            parts.append(causality_descriptions.get(causality, ""))
        
        return " ".join(parts)
    
    def _collect_caveats(
        self,
        claim_type: ClaimType,
        evidence_strength: EvidenceStrength,
        flags: List[ClaimFlag]
    ) -> List[str]:
        """Collect caveats for the assessment."""
        caveats = []
        
        # Caveat about sample size (always relevant)
        caveats.append(
            "Sample size adequacy could not be directly verified from evidence metadata."
        )
        
        # Caveat about causal claims
        if claim_type == ClaimType.CAUSAL:
            caveats.append(
                "Causal claims require experimental evidence or strong "
                "theoretical justification to be fully supported."
            )
        
        # Caveat if evidence is limited
        if evidence_strength.total_evidence_pieces <= 2:
            caveats.append(
                "Assessment based on limited evidence pieces. "
                "Additional evidence would increase assessment confidence."
            )
        
        # Caveat if there's contradicting evidence
        if evidence_strength.contradicting_evidence > 0:
            caveats.append(
                f"Note: {evidence_strength.contradicting_evidence} evidence "
                f"piece(s) contradict this claim."
            )
        
        return caveats
    
    def _identify_alternatives(
        self,
        claim_type: ClaimType,
        mappings: List[EvidenceMapping]
    ) -> List[str]:
        """Identify alternative interpretations of the evidence."""
        alternatives = []
        
        if claim_type == ClaimType.CAUSAL:
            alternatives.append(
                "The observed relationship may be correlational rather than causal."
            )
            alternatives.append(
                "Uncontrolled confounding variables may explain the relationship."
            )
        
        if claim_type == ClaimType.COMPARATIVE:
            alternatives.append(
                "Differences may be due to population differences rather than intervention effects."
            )
        
        if claim_type == ClaimType.PREDICTIVE:
            alternatives.append(
                "Predictions are based on historical patterns that may not continue."
            )
        
        # If evidence is mixed, note this
        contradicting = [m for m in mappings if not m.supports_claim]
        if contradicting:
            alternatives.append(
                "Alternative: The contradicting evidence may indicate the claim "
                "is true only under certain conditions."
            )
        
        return alternatives


def determine_revision_needed(
    support_level: SupportLevel,
    flags: List[ClaimFlag]
) -> bool:
    """
    Determine if a claim requires revision.
    
    Args:
        support_level: The assessed support level
        flags: List of raised flags
        
    Returns:
        True if claim should be revised
    """
    # Revision needed if unsupported or contradicted
    if support_level in [SupportLevel.UNSUPPORTED, SupportLevel.CONTRADICTED]:
        return True
    
    # Revision needed if any error-level flags
    if any(f.severity == "error" for f in flags):
        return True
    
    return False


def suggest_revision(
    claim: ClaimInput,
    claim_type: ClaimType,
    assessment: SupportAssessment,
    flags: List[ClaimFlag]
) -> Optional[str]:
    """
    Suggest a revised version of the claim.
    
    NOTE: This agent does NOT generate new claims. It only suggests
    structural modifications to align the claim with evidence.
    
    Args:
        claim: The original claim
        claim_type: The claim type
        assessment: The support assessment
        flags: Raised flags
        
    Returns:
        Suggested revision guidance, or None
    """
    suggestions = []
    
    # Check for correlation/causation issue
    if any(f.flag_type == FlagType.CORRELATION_AS_CAUSATION for f in flags):
        suggestions.append(
            "Replace causal language (e.g., 'causes', 'leads to') with "
            "associational language (e.g., 'is associated with', 'correlates with')."
        )
    
    # Check for overstatement
    if any(f.flag_type == FlagType.OVERSTATED_CLAIM for f in flags):
        suggestions.append(
            "Soften absolute terms (e.g., replace 'always' with 'often', "
            "'all' with 'most', 'proves' with 'suggests')."
        )
    
    # Check for weak support
    if assessment.support_level == SupportLevel.WEAKLY_SUPPORTED:
        suggestions.append(
            "Add qualifying language to reflect uncertainty "
            "(e.g., 'preliminary evidence suggests', 'initial analysis indicates')."
        )
    
    # Check for unsupported
    if assessment.support_level in [SupportLevel.UNSUPPORTED, SupportLevel.INSUFFICIENT_EVIDENCE]:
        suggestions.append(
            "This claim requires additional supporting evidence before publication. "
            "Consider removing until evidence is available."
        )
    
    # Check for contradicted
    if assessment.support_level == SupportLevel.CONTRADICTED:
        suggestions.append(
            "Evidence contradicts this claim. The claim should be removed or reversed."
        )
    
    if suggestions:
        return " ".join(suggestions)
    
    return None
