"""
Custom exceptions for Visualization Recommendation & Validation Agent.

All exceptions inherit from a common base class for consistent handling.
"""


class VisualizationAdvisorError(Exception):
    """Base exception for all visualization advisor errors."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class SchemaValidationError(VisualizationAdvisorError):
    """Raised when input data fails schema validation."""
    pass


class DataTypeInferenceError(VisualizationAdvisorError):
    """Raised when data type cannot be reliably inferred."""
    pass


class UnsupportedIntentError(VisualizationAdvisorError):
    """Raised when analytical intent is not supported."""
    pass


class ValidationError(VisualizationAdvisorError):
    """Raised when visualization validation fails critically."""
    pass


class InsufficientDataError(VisualizationAdvisorError):
    """Raised when there is insufficient data for recommendations."""
    pass
