"""
Evidence Mapper Module

Maps evidence to claims using deterministic matching algorithms.
Assesses relevance and support direction without speculation.
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from insight_validation_agent.schemas import (
    ClaimInput,
    EvidenceInput,
    EvidenceMapping,
    EvidenceStrength,
    EvidenceType,
    ValidationConfig,
)


class EvidenceMapper:
    """
    Maps evidence items to claims and assesses support.
    
    Uses deterministic matching based on:
    - Explicit claim-evidence relationships
    - Variable name matching
    - Evidence type compatibility
    - Quantitative alignment
    """
    
    def __init__(self, config: ValidationConfig):
        """
        Initialize the evidence mapper.
        
        Args:
            config: Validation configuration
        """
        self.config = config
    
    def map_evidence_to_claim(
        self,
        claim: ClaimInput,
        evidence_list: List[EvidenceInput],
        claim_variables: List[str]
    ) -> List[EvidenceMapping]:
        """
        Map all relevant evidence to a specific claim.
        
        Args:
            claim: The claim to map evidence to
            evidence_list: All available evidence
            claim_variables: Variables extracted from the claim
            
        Returns:
            List of evidence mappings for this claim
        """
        mappings = []
        
        for evidence in evidence_list:
            # Check if evidence is explicitly linked to this claim
            explicit_link = claim.claim_id in evidence.related_claim_ids
            
            # Calculate relevance score
            relevance = self._calculate_relevance(
                claim, evidence, claim_variables, explicit_link
            )
            
            # Skip if not relevant enough (without explicit link, require meaningful relevance)
            if relevance < 0.35:
                continue
            
            # Determine if evidence supports or contradicts
            supports, interpretation = self._assess_support_direction(
                claim, evidence
            )
            
            mappings.append(EvidenceMapping(
                evidence_id=evidence.evidence_id,
                evidence_type=evidence.evidence_type,
                relevance_score=round(relevance, 3),
                supports_claim=supports,
                interpretation=interpretation
            ))
        
        # Sort by relevance and limit
        mappings.sort(key=lambda m: m.relevance_score, reverse=True)
        return mappings[:self.config.max_evidence_per_claim]
    
    def _calculate_relevance(
        self,
        claim: ClaimInput,
        evidence: EvidenceInput,
        claim_variables: List[str],
        explicit_link: bool
    ) -> float:
        """
        Calculate relevance score between claim and evidence.
        
        Args:
            claim: The claim
            evidence: The evidence
            claim_variables: Variables from the claim
            explicit_link: Whether evidence explicitly references this claim
            
        Returns:
            Relevance score between 0 and 1
        """
        if explicit_link:
            return 1.0
        
        score = 0.0
        max_score = 0.0
        
        # Check variable overlap
        evidence_text = evidence.description.lower()
        for var in claim_variables:
            max_score += 0.2
            if var.lower() in evidence_text:
                score += 0.2
        
        # Check evidence type compatibility with claim type
        max_score += 0.3
        score += self._type_compatibility_score(claim, evidence)
        
        # Check for matching quantifiers
        claim_text = claim.claim_text.lower()
        max_score += 0.3
        
        # Extract numbers from claim and evidence
        claim_numbers = set(re.findall(r'\d+(?:\.\d+)?', claim_text))
        evidence_numbers = set(re.findall(r'\d+(?:\.\d+)?', evidence_text))
        
        if claim_numbers and evidence_numbers:
            overlap = len(claim_numbers & evidence_numbers)
            score += 0.3 * min(overlap / len(claim_numbers), 1.0)
        
        # Text similarity (simple word overlap)
        max_score += 0.2
        claim_words = set(re.findall(r'\b[a-z]{3,}\b', claim_text))
        evidence_words = set(re.findall(r'\b[a-z]{3,}\b', evidence_text))
        
        if claim_words:
            word_overlap = len(claim_words & evidence_words) / len(claim_words)
            score += 0.2 * word_overlap
        
        # Normalize score
        if max_score > 0:
            return min(score / max_score, 1.0)
        return 0.0
    
    def _type_compatibility_score(
        self,
        claim: ClaimInput,
        evidence: EvidenceInput
    ) -> float:
        """
        Score how compatible the evidence type is with the claim type.
        
        Args:
            claim: The claim
            evidence: The evidence
            
        Returns:
            Compatibility score (0.0 to 0.3)
        """
        from insight_validation_agent.schemas import ClaimType
        
        claim_type = claim.claim_type
        evidence_type = evidence.evidence_type
        
        # High compatibility mappings
        high_compat = {
            ClaimType.DESCRIPTIVE: [
                EvidenceType.DESCRIPTIVE_STATISTIC,
                EvidenceType.AGGREGATION
            ],
            ClaimType.COMPARATIVE: [
                EvidenceType.STATISTICAL_TEST,
                EvidenceType.DESCRIPTIVE_STATISTIC,
                EvidenceType.AGGREGATION
            ],
            ClaimType.CORRELATIONAL: [
                EvidenceType.CORRELATION_ANALYSIS,
                EvidenceType.REGRESSION_RESULT
            ],
            ClaimType.CAUSAL: [
                EvidenceType.STATISTICAL_TEST,
                EvidenceType.REGRESSION_RESULT
            ],
            ClaimType.PREDICTIVE: [
                EvidenceType.REGRESSION_RESULT,
                EvidenceType.STATISTICAL_TEST
            ],
            ClaimType.PRESCRIPTIVE: [
                EvidenceType.STATISTICAL_TEST,
                EvidenceType.AGGREGATION
            ]
        }
        
        if claim_type and evidence_type in high_compat.get(claim_type, []):
            return 0.3
        
        # Medium compatibility for any statistical evidence
        if evidence_type in [
            EvidenceType.STATISTICAL_TEST,
            EvidenceType.DESCRIPTIVE_STATISTIC
        ]:
            return 0.2
        
        # Low baseline compatibility
        return 0.1
    
    def _assess_support_direction(
        self,
        claim: ClaimInput,
        evidence: EvidenceInput
    ) -> Tuple[bool, str]:
        """
        Determine if evidence supports or contradicts the claim.
        
        Args:
            claim: The claim
            evidence: The evidence
            
        Returns:
            Tuple of (supports_claim: bool, interpretation: str)
        """
        # For statistical evidence, check significance
        if evidence.statistical:
            stat = evidence.statistical
            p_value = stat.p_value
            
            if p_value is not None:
                alpha = self.config.default_alpha
                if p_value < alpha:
                    return True, f"Statistical test significant (p={p_value:.4f} < {alpha})"
                else:
                    return False, f"Statistical test not significant (p={p_value:.4f} >= {alpha})"
        
        # For correlation evidence
        if evidence.correlation:
            corr = evidence.correlation
            coef = abs(corr.correlation_coefficient)
            
            if coef >= self.config.strong_correlation_threshold:
                direction = "positive" if corr.correlation_coefficient > 0 else "negative"
                return True, f"Strong {direction} correlation (r={corr.correlation_coefficient:.3f})"
            elif coef >= self.config.weak_correlation_threshold:
                direction = "positive" if corr.correlation_coefficient > 0 else "negative"
                return True, f"Moderate {direction} correlation (r={corr.correlation_coefficient:.3f})"
            else:
                return False, f"Weak/no correlation (r={corr.correlation_coefficient:.3f})"
        
        # For descriptive evidence, check value alignment
        if evidence.descriptive:
            desc = evidence.descriptive
            # Extract numbers from claim
            claim_numbers = re.findall(
                r'(\d+(?:\.\d+)?)\s*%?', 
                claim.claim_text
            )
            
            if claim_numbers and isinstance(desc.value, (int, float)):
                # Check if evidence value is close to claimed value
                for num_str in claim_numbers:
                    num = float(num_str)
                    if abs(num - desc.value) / max(abs(num), 0.01) < 0.1:
                        return True, f"Descriptive value matches claim ({desc.value})"
                
                return False, f"Descriptive value ({desc.value}) differs from claim"
        
        # Default: cannot determine direction
        return True, "Evidence potentially relevant but direction uncertain"
    
    def calculate_evidence_strength(
        self,
        mappings: List[EvidenceMapping]
    ) -> EvidenceStrength:
        """
        Calculate overall evidence strength from mappings.
        
        Args:
            mappings: List of evidence mappings for a claim
            
        Returns:
            EvidenceStrength assessment
        """
        supporting = [m for m in mappings if m.supports_claim]
        contradicting = [m for m in mappings if not m.supports_claim]
        
        # Calculate weighted support
        support_weight = sum(m.relevance_score for m in supporting)
        contradict_weight = sum(m.relevance_score for m in contradicting)
        
        total_weight = support_weight + contradict_weight
        if total_weight > 0:
            overall_weight = (support_weight - contradict_weight) / total_weight
        else:
            overall_weight = 0.0
        
        # Find strongest evidence on each side
        strongest_support = None
        strongest_contradiction = None
        
        if supporting:
            best_support = max(supporting, key=lambda m: m.relevance_score)
            strongest_support = best_support.interpretation
        
        if contradicting:
            best_contradict = max(contradicting, key=lambda m: m.relevance_score)
            strongest_contradiction = best_contradict.interpretation
        
        return EvidenceStrength(
            total_evidence_pieces=len(mappings),
            supporting_evidence=len(supporting),
            contradicting_evidence=len(contradicting),
            neutral_evidence=0,  # All mapped evidence has a direction
            strongest_support=strongest_support,
            strongest_contradiction=strongest_contradiction,
            overall_weight=round(overall_weight, 3)
        )
    
    def find_unused_evidence(
        self,
        all_evidence: List[EvidenceInput],
        all_mappings: Dict[str, List[EvidenceMapping]]
    ) -> List[str]:
        """
        Find evidence that wasn't matched to any claim.
        
        Args:
            all_evidence: All available evidence
            all_mappings: Mappings by claim_id
            
        Returns:
            List of unused evidence IDs
        """
        used_ids = set()
        for mappings in all_mappings.values():
            for mapping in mappings:
                used_ids.add(mapping.evidence_id)
        
        all_ids = {e.evidence_id for e in all_evidence}
        
        return list(all_ids - used_ids)
