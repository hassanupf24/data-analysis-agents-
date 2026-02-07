"""
Structured logging for the Data Quality Auditor Agent.

Provides deterministic, reproducible logging with structured output
suitable for auditing and debugging.
"""

import logging
import json
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from functools import wraps
import time


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add extra fields if present
        if hasattr(record, "extra_data"):
            log_entry["data"] = record.extra_data
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry, default=str)


class AuditLogger:
    """
    Structured logger for audit operations.
    
    Provides consistent logging with support for:
    - Structured JSON output
    - Operation timing
    - Reproducibility metadata
    - Hierarchical context
    """
    
    def __init__(
        self,
        name: str = "data_quality_auditor",
        level: int = logging.INFO,
        json_output: bool = False
    ):
        """
        Initialize the audit logger.
        
        Args:
            name: Logger name
            level: Logging level
            json_output: If True, output structured JSON logs
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.json_output = json_output
        self._context: Dict[str, Any] = {}
        
        # Remove existing handlers to avoid duplicates
        self.logger.handlers.clear()
        
        # Create handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        
        if json_output:
            handler.setFormatter(StructuredFormatter())
        else:
            handler.setFormatter(logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            ))
        
        self.logger.addHandler(handler)
    
    def set_context(self, **kwargs) -> None:
        """Set persistent context that will be included in all log messages."""
        self._context.update(kwargs)
    
    def clear_context(self) -> None:
        """Clear all context."""
        self._context.clear()
    
    def _log(
        self,
        level: int,
        message: str,
        extra_data: Optional[Dict[str, Any]] = None
    ) -> None:
        """Internal logging method."""
        data = {**self._context}
        if extra_data:
            data.update(extra_data)
        
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "",
            0,
            message,
            (),
            None
        )
        if data:
            record.extra_data = data
        
        self.logger.handle(record)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, kwargs if kwargs else None)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        self._log(logging.INFO, message, kwargs if kwargs else None)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, kwargs if kwargs else None)
    
    def error(self, message: str, **kwargs) -> None:
        """Log error message."""
        self._log(logging.ERROR, message, kwargs if kwargs else None)
    
    def critical(self, message: str, **kwargs) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, message, kwargs if kwargs else None)
    
    def audit_start(self, audit_id: str, file_path: Optional[str] = None) -> None:
        """Log the start of an audit operation."""
        self.set_context(audit_id=audit_id)
        self.info(
            "Audit started",
            file_path=file_path,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    
    def audit_end(
        self,
        audit_id: str,
        success: bool,
        duration_seconds: float,
        issues_found: int = 0
    ) -> None:
        """Log the end of an audit operation."""
        self.info(
            "Audit completed",
            success=success,
            duration_seconds=round(duration_seconds, 3),
            issues_found=issues_found
        )
        self.clear_context()
    
    def check_start(self, check_name: str) -> float:
        """Log the start of an audit check, return start time."""
        self.debug(f"Starting check: {check_name}")
        return time.time()
    
    def check_end(self, check_name: str, start_time: float, issues: int = 0) -> None:
        """Log the end of an audit check."""
        duration = time.time() - start_time
        self.debug(
            f"Completed check: {check_name}",
            duration_ms=round(duration * 1000, 2),
            issues_found=issues
        )


def get_logger(
    name: str = "data_quality_auditor",
    level: int = logging.INFO,
    json_output: bool = False
) -> AuditLogger:
    """Get or create an audit logger instance."""
    return AuditLogger(name=name, level=level, json_output=json_output)


def log_operation(logger: Optional[AuditLogger] = None):
    """
    Decorator to log function entry, exit, and timing.
    
    Args:
        logger: Optional logger instance. If None, creates a default logger.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            _logger = logger or get_logger()
            start_time = time.time()
            func_name = func.__name__
            
            _logger.debug(f"Entering {func_name}")
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                _logger.debug(
                    f"Exiting {func_name}",
                    duration_ms=round(duration * 1000, 2),
                    success=True
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                _logger.error(
                    f"Error in {func_name}",
                    duration_ms=round(duration * 1000, 2),
                    error=str(e),
                    error_type=type(e).__name__
                )
                raise
        
        return wrapper
    return decorator
