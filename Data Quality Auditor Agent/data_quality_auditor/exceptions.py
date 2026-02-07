"""
Custom exceptions for the Data Quality Auditor Agent.

All exceptions inherit from a base DataQualityAuditorError for easy catching.
"""


class DataQualityAuditorError(Exception):
    """Base exception for all Data Quality Auditor errors."""
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> dict:
        """Serialize exception to dictionary for logging."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }


class DataSourceError(DataQualityAuditorError):
    """Raised when there's an issue with the data source."""
    pass


class FileNotFoundError(DataSourceError):
    """Raised when the specified file cannot be found."""
    pass


class FileFormatError(DataSourceError):
    """Raised when the file format is unsupported or cannot be detected."""
    pass


class FileParseError(DataSourceError):
    """Raised when the file cannot be parsed."""
    pass


class ValidationError(DataQualityAuditorError):
    """Raised when input validation fails."""
    pass


class ConfigurationError(DataQualityAuditorError):
    """Raised when configuration is invalid."""
    pass


class AuditError(DataQualityAuditorError):
    """Raised when an error occurs during the audit process."""
    pass


class InsufficientDataError(AuditError):
    """Raised when there's insufficient data to perform an analysis."""
    pass


class MemoryLimitError(AuditError):
    """Raised when the data exceeds memory limits."""
    pass
