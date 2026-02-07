"""
Custom exceptions for Insight Validation Agent

Defines a hierarchy of exceptions for different error scenarios
during claim validation and evidence assessment.
"""

from typing import Any, Dict, Optional


class InsightValidationError(Exception):
    """Base exception for all insight validation errors."""
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class ValidationRequestError(InsightValidationError):
    """Error in validation request (invalid input)."""
    pass


class EvidenceMappingError(InsightValidationError):
    """Error during evidence mapping to claims."""
    pass


class ClaimParsingError(InsightValidationError):
    """Error parsing or interpreting a claim."""
    pass


class InsufficientEvidenceError(InsightValidationError):
    """Not enough evidence to validate claims."""
    pass


class ConfigurationError(InsightValidationError):
    """Invalid configuration provided."""
    pass


class ValidationProcessError(InsightValidationError):
    """Error during the validation process."""
    pass
