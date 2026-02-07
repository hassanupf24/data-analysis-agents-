"""
Insight Validation and Claim Checker Agent - Main Implementation

This is the central orchestrator that validates analytical claims
against evidence. It maintains a single responsibility: assess
whether claims are supported by data.

Responsibility Boundary:
- ACCEPT explicit claims and evidence as input
- MAP claims to required evidence
- ASSESS strength of support
- FLAG unsupported or overstated claims
- DISTINGUISH correlation from causation
- PRODUCE structured validation reports
- LOG all operations for reproducibility

Non-Responsibilities:
- Generate NEW claims
- Soften negative results
- Speculate beyond provided evidence
- Modify input data or claims
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import uuid
import time
import hashlib
import json

from insight_validation_agent.schemas import (
    # Input
    ValidationRequest,
    ValidationConfig,
    ClaimInput,
    EvidenceInput,
    # Output
    ValidationReport,
    ValidationMetadata,
    ClaimValidationResult,
    ClaimValidationTable,
    EvidenceSummary,
    EvidenceMapping,
    EvidenceStrength,
    SupportAssessment,
    ClaimFlag,
    # Enums
    ClaimType,
    SupportLevel,
    FlagType,
    EvidenceType,
)
from insight_validation_agent.classifiers import ClaimClassifier
from insight_validation_agent.evidence_mapper import EvidenceMapper
from insight_validation_agent.validators import (
    ClaimValidator,
    determine_revision_needed,
    suggest_revision,
)
from insight_validation_agent.core.logging import ValidationLogger, get_logger
from insight_validation_agent.exceptions import (
    InsightValidationError,
    ValidationRequestError,
    ValidationProcessError,
)

# Agent version for reproducibility
__version__ = "1.0.0"


class InsightValidationAgent:
    """
    The main Insight Validation and Claim Checker Agent.
    
    This agent validates analytical claims against provided evidence,
    assessing support strength and flagging issues.
    
    Single Responsibility:
        Validate claims against evidence and produce structured reports.
        
    Key Features:
        - Deterministic: Same input always produces same output
        - Evidence-first: Only assesses based on provided evidence
        - No speculation: Does not generate or modify claims
        - Auditable: Full logging and metadata for tracing
        - Reproducible: Includes input hashes and timestamps
    
    Usage:
        ```python
        agent = InsightValidationAgent()
        
        request = ValidationRequest(
            claims=[
                ClaimInput(
                    claim_id="c1",
                    claim_text="Sales increased by 50% due to the marketing campaign."
                )
            ],
            evidence=[
                EvidenceInput(
                    evidence_id="e1",
                    evidence_type=EvidenceType.STATISTICAL_TEST,
                    description="T-test comparing sales before/after campaign",
                    related_claim_ids=["c1"],
                    statistical=StatisticalEvidence(
                        test_name="Independent t-test",
                        statistic_value=4.5,
                        p_value=0.002,
                        effect_size=0.8
                    )
                )
            ]
        )
        
        result = agent.validate(request)
        print(result.model_dump_json(indent=2))
        ```
    
    Constraints:
        - Does NOT generate new claims
        - Does NOT soften negative results
        - Uses evidence-first logic only
        - Clearly distinguishes correlation from causation
    """
    
    def __init__(
        self,
        logger: Optional[ValidationLogger] = None,
        verbose: bool = False,
        json_logging: bool = False
    ):
        """
        Initialize the Insight Validation Agent.
        
        Args:
            logger: Optional custom logger. If None, creates default.
            verbose: If True, enables debug-level logging.
            json_logging: If True, outputs structured JSON logs.
        """
        import logging
        
        self.logger = logger or get_logger(
            name="insight_validation_agent",
            level=logging.DEBUG if verbose else logging.INFO,
            json_output=json_logging
        )
        
        # Initialize components
        self.classifier = ClaimClassifier()
        
        self.logger.info(
            f"InsightValidationAgent initialized",
            version=__version__
        )
    
    def validate(self, request: ValidationRequest) -> ValidationReport:
        """
        Validate all claims in the request against provided evidence.
        
        This method orchestrates the full validation process:
        1. Parse and classify claims
        2. Map evidence to claims
        3. Assess support strength
        4. Generate flags for issues
        5. Produce structured report
        
        Args:
            request: ValidationRequest with claims and evidence
            
        Returns:
            ValidationReport containing all results and metadata
            
        Raises:
            InsightValidationError: If validation fails
        """
        # Generate validation ID
        validation_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)
        start_timer = time.time()
        
        self.logger.validation_start(
            validation_id=validation_id,
            num_claims=len(request.claims),
            num_evidence=len(request.evidence)
        )
        
        try:
            # Validate input
            self._validate_request(request)
            
            # Compute input hash for reproducibility
            input_hash = self._compute_input_hash(request)
            
            # Initialize components with config
            config = request.config
            evidence_mapper = EvidenceMapper(config)
            claim_validator = ClaimValidator(config, self.classifier)
            
            # Process each claim
            claim_results: List[ClaimValidationResult] = []
            all_mappings: Dict[str, List[EvidenceMapping]] = {}
            total_flags = 0
            
            for claim in request.claims:
                result, mappings = self._process_claim(
                    claim=claim,
                    evidence_list=request.evidence,
                    evidence_mapper=evidence_mapper,
                    claim_validator=claim_validator,
                    config=config
                )
                claim_results.append(result)
                all_mappings[claim.claim_id] = mappings
                total_flags += len(result.flags)
            
            # Generate aggregated reports
            validation_table = self._build_validation_table(claim_results)
            evidence_summary = self._build_evidence_summary(
                request.evidence, all_mappings
            )
            
            # Generate overall assessment
            overall_assessment = self._generate_overall_assessment(
                claim_results, validation_table
            )
            critical_issues = self._identify_critical_issues(claim_results)
            recommendations = self._generate_recommendations(claim_results)
            
            # End timing
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            # Build metadata
            metadata = ValidationMetadata(
                validation_id=validation_id,
                request_id=request.request_id,
                validation_start_utc=start_time,
                validation_end_utc=end_time,
                duration_seconds=round(duration, 3),
                agent_version=__version__,
                config_used=config.model_dump(),
                input_hash=input_hash
            )
            
            # Construct report
            report = ValidationReport(
                metadata=metadata,
                claim_results=claim_results,
                validation_table=validation_table,
                evidence_summary=evidence_summary,
                overall_assessment=overall_assessment,
                critical_issues=critical_issues,
                recommendations=recommendations,
                assumptions=self._list_assumptions(),
                limitations=self._list_limitations()
            )
            
            self.logger.validation_end(
                validation_id=validation_id,
                success=True,
                duration_seconds=duration,
                claims_validated=len(claim_results),
                flags_raised=total_flags
            )
            
            return report
            
        except Exception as e:
            end_time = datetime.now(timezone.utc)
            duration = time.time() - start_timer
            
            self.logger.validation_end(
                validation_id=validation_id,
                success=False,
                duration_seconds=duration
            )
            
            if isinstance(e, InsightValidationError):
                raise
            
            raise ValidationProcessError(
                f"Validation failed: {e}",
                details={"validation_id": validation_id, "error_type": type(e).__name__}
            ) from e
    
    def _validate_request(self, request: ValidationRequest) -> None:
        """Validate the input request."""
        if not request.claims:
            raise ValidationRequestError(
                "At least one claim must be provided",
                details={"claims_count": 0}
            )
        
        # Check for duplicate claim IDs
        claim_ids = [c.claim_id for c in request.claims]
        if len(claim_ids) != len(set(claim_ids)):
            raise ValidationRequestError(
                "Duplicate claim IDs found",
                details={"claim_ids": claim_ids}
            )
        
        # Check for duplicate evidence IDs
        evidence_ids = [e.evidence_id for e in request.evidence]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValidationRequestError(
                "Duplicate evidence IDs found",
                details={"evidence_ids": evidence_ids}
            )
    
    def _compute_input_hash(self, request: ValidationRequest) -> str:
        """Compute hash of input for reproducibility."""
        # Create deterministic string representation
        input_data = {
            "claims": [c.model_dump() for c in request.claims],
            "evidence": [e.model_dump() for e in request.evidence],
            "config": request.config.model_dump()
        }
        input_str = json.dumps(input_data, sort_keys=True, default=str)
        return hashlib.sha256(input_str.encode()).hexdigest()
    
    def _process_claim(
        self,
        claim: ClaimInput,
        evidence_list: List[EvidenceInput],
        evidence_mapper: EvidenceMapper,
        claim_validator: ClaimValidator,
        config: ValidationConfig
    ) -> tuple:
        """
        Process a single claim through the validation pipeline.
        
        Returns:
            Tuple of (ClaimValidationResult, list of mappings)
        """
        start_time = self.logger.claim_evaluation_start(
            claim.claim_id,
            claim.claim_type.value if claim.claim_type else "auto-detect"
        )
        
        # Step 1: Classify claim type
        claim_type, type_confidence = self.classifier.classify(claim)
        
        # Step 2: Extract variables from claim
        variables = self.classifier.extract_variables(claim)
        
        # Step 3: Map evidence to claim
        map_start = self.logger.evidence_mapping_start(claim.claim_id)
        mappings = evidence_mapper.map_evidence_to_claim(
            claim, evidence_list, variables
        )
        self.logger.evidence_mapping_end(
            claim.claim_id, map_start,
            matched=len(mappings),
            total=len(evidence_list)
        )
        
        # Step 4: Calculate evidence strength
        evidence_strength = evidence_mapper.calculate_evidence_strength(mappings)
        
        # Step 5: Validate claim
        assessment, flags = claim_validator.validate(
            claim, claim_type, evidence_strength, mappings
        )
        
        # Step 6: Determine support status
        is_supported = assessment.support_level in [
            SupportLevel.STRONGLY_SUPPORTED,
            SupportLevel.MODERATELY_SUPPORTED
        ]
        
        # Step 7: Check if revision needed
        requires_revision = determine_revision_needed(assessment.support_level, flags)
        
        # Step 8: Suggest revision if needed
        suggested_revision = None
        if requires_revision:
            suggested_revision = suggest_revision(claim, claim_type, assessment, flags)
        
        # Log any flags
        for flag in flags:
            self.logger.flag_raised(
                claim.claim_id,
                flag.flag_type.value,
                flag.severity,
                flag.message
            )
        
        result = ClaimValidationResult(
            claim_id=claim.claim_id,
            claim_text=claim.claim_text,
            detected_claim_type=claim_type,
            evidence_mappings=mappings,
            evidence_strength=evidence_strength,
            assessment=assessment,
            flags=flags,
            is_supported=is_supported,
            requires_revision=requires_revision,
            suggested_revision=suggested_revision
        )
        
        self.logger.claim_evaluation_end(
            claim.claim_id,
            start_time,
            assessment.support_level.value,
            len(flags)
        )
        
        return result, mappings
    
    def _build_validation_table(
        self,
        claim_results: List[ClaimValidationResult]
    ) -> ClaimValidationTable:
        """Build tabular summary of all validations."""
        
        # Count by claim type
        by_type: Dict[str, int] = {}
        for result in claim_results:
            type_name = result.detected_claim_type.value
            by_type[type_name] = by_type.get(type_name, 0) + 1
        
        # Count by support level
        by_support: Dict[str, int] = {}
        for result in claim_results:
            level = result.assessment.support_level.value
            by_support[level] = by_support.get(level, 0) + 1
        
        # Count by flag type
        by_flag: Dict[str, int] = {}
        for result in claim_results:
            for flag in result.flags:
                flag_name = flag.flag_type.value
                by_flag[flag_name] = by_flag.get(flag_name, 0) + 1
        
        # Build rows for easy display
        rows = []
        for result in claim_results:
            rows.append({
                "claim_id": result.claim_id,
                "claim_type": result.detected_claim_type.value,
                "support_level": result.assessment.support_level.value,
                "is_supported": result.is_supported,
                "requires_revision": result.requires_revision,
                "flag_count": len(result.flags),
                "confidence": result.assessment.confidence.value
            })
        
        supported = sum(1 for r in claim_results if r.is_supported)
        flagged = sum(1 for r in claim_results if r.flags)
        
        return ClaimValidationTable(
            total_claims=len(claim_results),
            supported_claims=supported,
            unsupported_claims=len(claim_results) - supported,
            flagged_claims=flagged,
            by_claim_type=by_type,
            by_support_level=by_support,
            by_flag_type=by_flag,
            rows=rows
        )
    
    def _build_evidence_summary(
        self,
        evidence_list: List[EvidenceInput],
        all_mappings: Dict[str, List[EvidenceMapping]]
    ) -> EvidenceSummary:
        """Build summary of evidence utilization."""
        
        # Count by type
        by_type: Dict[str, int] = {}
        for evidence in evidence_list:
            type_name = evidence.evidence_type.value
            by_type[type_name] = by_type.get(type_name, 0) + 1
        
        # Find used evidence IDs
        used_ids = set()
        for mappings in all_mappings.values():
            for m in mappings:
                used_ids.add(m.evidence_id)
        
        # Find unused
        all_ids = {e.evidence_id for e in evidence_list}
        unused = list(all_ids - used_ids)
        
        # Calculate utilization
        utilization = len(used_ids) / len(evidence_list) if evidence_list else 0.0
        
        # Quality notes
        quality_notes = []
        if unused:
            quality_notes.append(
                f"{len(unused)} evidence piece(s) not matched to any claim."
            )
        if not evidence_list:
            quality_notes.append(
                "No evidence provided. All claims marked as insufficient evidence."
            )
        
        return EvidenceSummary(
            total_evidence_pieces=len(evidence_list),
            evidence_by_type=by_type,
            evidence_utilization=round(utilization, 3),
            unused_evidence_ids=unused,
            evidence_quality_notes=quality_notes
        )
    
    def _generate_overall_assessment(
        self,
        claim_results: List[ClaimValidationResult],
        validation_table: ClaimValidationTable
    ) -> str:
        """Generate overall assessment narrative."""
        total = validation_table.total_claims
        supported = validation_table.supported_claims
        unsupported = validation_table.unsupported_claims
        flagged = validation_table.flagged_claims
        
        support_rate = (supported / total * 100) if total > 0 else 0
        
        parts = []
        parts.append(
            f"Validated {total} analytical claim(s). "
            f"{supported} ({support_rate:.0f}%) are adequately supported by evidence."
        )
        
        if unsupported > 0:
            parts.append(
                f"{unsupported} claim(s) lack sufficient evidence support."
            )
        
        if flagged > 0:
            parts.append(
                f"{flagged} claim(s) have validation flags requiring attention."
            )
        
        # Add specific concerns
        causation_issues = validation_table.by_flag_type.get(
            FlagType.CORRELATION_AS_CAUSATION.value, 0
        )
        if causation_issues > 0:
            parts.append(
                f"NOTE: {causation_issues} claim(s) may conflate correlation with causation."
            )
        
        overstated = validation_table.by_flag_type.get(
            FlagType.OVERSTATED_CLAIM.value, 0
        )
        if overstated > 0:
            parts.append(
                f"NOTE: {overstated} claim(s) may be overstated relative to evidence."
            )
        
        return " ".join(parts)
    
    def _identify_critical_issues(
        self,
        claim_results: List[ClaimValidationResult]
    ) -> List[str]:
        """Identify the most critical issues across all claims."""
        critical = []
        
        # Find error-severity flags
        for result in claim_results:
            for flag in result.flags:
                if flag.severity == "error":
                    critical.append(
                        f"Claim '{result.claim_id}': {flag.message}"
                    )
        
        # Find contradicted claims
        for result in claim_results:
            if result.assessment.support_level == SupportLevel.CONTRADICTED:
                critical.append(
                    f"Claim '{result.claim_id}' is contradicted by evidence."
                )
        
        return critical[:10]  # Limit to top 10
    
    def _generate_recommendations(
        self,
        claim_results: List[ClaimValidationResult]
    ) -> List[str]:
        """Generate actionable recommendations."""
        recs = set()  # Use set to avoid duplicates
        
        # Count issue types
        unsupported_count = 0
        causation_count = 0
        overstatement_count = 0
        
        for result in claim_results:
            if not result.is_supported:
                unsupported_count += 1
            
            for flag in result.flags:
                if flag.flag_type == FlagType.CORRELATION_AS_CAUSATION:
                    causation_count += 1
                elif flag.flag_type == FlagType.OVERSTATED_CLAIM:
                    overstatement_count += 1
        
        # Generate recommendations based on patterns
        if unsupported_count > 0:
            recs.add(
                f"Provide additional evidence for {unsupported_count} unsupported claim(s), "
                f"or revise/remove them."
            )
        
        if causation_count > 0:
            recs.add(
                "Review causal language in claims. Replace causal terms with "
                "correlational language unless experimental evidence exists."
            )
        
        if overstatement_count > 0:
            recs.add(
                "Moderate language in overstated claims. Use hedging words "
                "(e.g., 'suggests', 'may indicate') where evidence is limited."
            )
        
        # General recommendations
        recs.add(
            "Ensure all quantitative assertions in claims are traceable to specific evidence."
        )
        
        return list(recs)
    
    def _list_assumptions(self) -> List[str]:
        """List assumptions made during validation."""
        return [
            "Claims are interpreted at face value without domain-specific inference.",
            "Evidence-claim matching uses deterministic text and metadata matching.",
            "Support assessment is based solely on provided evidence structure.",
            "Causality determination requires explicit experimental evidence metadata.",
            "Quantitative alignment is assessed through numeric pattern matching.",
            "All provided evidence is assumed to be correctly computed and valid."
        ]
    
    def _list_limitations(self) -> List[str]:
        """List limitations of this validation."""
        return [
            "Cannot assess the correctness of underlying statistical analyses.",
            "Cannot verify sample sizes or data collection methodology.",
            "Cannot detect all forms of statistical misinterpretation.",
            "Does not have access to the underlying dataset.",
            "Cannot assess domain-specific validity of claims.",
            "Text-based claim parsing may miss nuanced interpretations.",
            "Cannot detect all confounding variables or selection biases."
        ]
