"""
Custom Exceptions for EDA Narrator Agent

Defines a hierarchy of exceptions for clear error handling and debugging.
All exceptions include context information for reproducibility.
"""

from typing import Any, Dict, Optional


class EDANarratorError(Exception):
    """
    Base exception for all EDA Narrator Agent errors.
    
    All agent-specific exceptions inherit from this class,
    allowing consumers to catch all agent errors with a single handler.
    """
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the exception.
        
        Args:
            message: Human-readable error description
            details: Optional dictionary of additional context
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            detail_str = ", ".join(f"{k}={v}" for k, v in self.details.items())
            return f"{self.message} [{detail_str}]"
        return self.message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for logging/serialization."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }


class DataLoadError(EDANarratorError):
    """Raised when data cannot be loaded from the source."""
    pass


class AnalysisError(EDANarratorError):
    """Raised when EDA analysis fails."""
    pass


class ValidationError(EDANarratorError):
    """Raised when input validation fails."""
    pass


class InsufficientDataError(EDANarratorError):
    """Raised when dataset has insufficient data for analysis."""
    pass


class ColumnNotFoundError(EDANarratorError):
    """Raised when a specified column is not found in the dataset."""
    pass


class ComputationError(EDANarratorError):
    """Raised when a statistical computation fails."""
    pass
