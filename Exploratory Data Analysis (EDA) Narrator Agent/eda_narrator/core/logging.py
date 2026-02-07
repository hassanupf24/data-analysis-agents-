"""
Structured Logging for EDA Narrator Agent

Provides JSON-structured logging with context for reproducibility and auditing.
All operations are logged with timestamps and relevant metadata.
"""

import json
import logging
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class JsonFormatter(logging.Formatter):
    """Custom formatter that outputs JSON-structured logs."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
        }
        
        # Add extra fields if present
        if hasattr(record, "extra_fields"):
            log_entry.update(record.extra_fields)
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry)


class StandardFormatter(logging.Formatter):
    """Human-readable formatter with structured context."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record for human readability."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        base = f"[{timestamp}] [{record.levelname:8}] {record.getMessage()}"
        
        # Add extra fields if present
        if hasattr(record, "extra_fields") and record.extra_fields:
            extras = " | ".join(f"{k}={v}" for k, v in record.extra_fields.items())
            base = f"{base} | {extras}"
        
        return base


class EDALogger:
    """
    Structured logger for EDA Narrator Agent.
    
    Provides consistent logging interface with support for both
    human-readable and JSON output formats.
    """
    
    def __init__(
        self,
        name: str,
        level: int = logging.INFO,
        json_output: bool = False
    ):
        """
        Initialize the logger.
        
        Args:
            name: Logger name
            level: Logging level
            json_output: If True, output JSON-formatted logs
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.logger.handlers = []  # Clear existing handlers
        
        # Create handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        
        # Set formatter
        if json_output:
            handler.setFormatter(JsonFormatter())
        else:
            handler.setFormatter(StandardFormatter())
        
        self.logger.addHandler(handler)
        self.json_output = json_output
    
    def _log(
        self,
        level: int,
        message: str,
        **kwargs: Any
    ) -> None:
        """Internal logging method with extra fields support."""
        extra = {"extra_fields": kwargs} if kwargs else {}
        self.logger.log(level, message, extra=extra)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, **kwargs)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message."""
        self._log(logging.INFO, message, **kwargs)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, **kwargs)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message."""
        self._log(logging.ERROR, message, **kwargs)
    
    def critical(self, message: str, **kwargs: Any) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, message, **kwargs)
    
    # EDA-specific logging methods
    
    def analysis_start(
        self,
        analysis_id: str,
        file_path: Optional[str] = None,
        dataset_name: Optional[str] = None
    ) -> None:
        """Log analysis start event."""
        self.info(
            "EDA analysis started",
            analysis_id=analysis_id,
            file_path=file_path,
            dataset_name=dataset_name
        )
    
    def analysis_end(
        self,
        analysis_id: str,
        success: bool,
        duration_seconds: float,
        facts_discovered: int = 0
    ) -> None:
        """Log analysis end event."""
        level = logging.INFO if success else logging.ERROR
        self._log(
            level,
            "EDA analysis completed" if success else "EDA analysis failed",
            analysis_id=analysis_id,
            success=success,
            duration_seconds=round(duration_seconds, 3),
            facts_discovered=facts_discovered
        )
    
    def computation_start(self, computation_name: str) -> float:
        """Log start of a computation, return start time."""
        self.debug(f"Starting computation: {computation_name}")
        return time.time()
    
    def computation_end(
        self,
        computation_name: str,
        start_time: float,
        **result_metadata: Any
    ) -> None:
        """Log end of a computation with duration."""
        duration = time.time() - start_time
        self.debug(
            f"Completed computation: {computation_name}",
            duration_ms=round(duration * 1000, 2),
            **result_metadata
        )
    
    def column_analyzed(
        self,
        column: str,
        column_type: str,
        analysis_type: str
    ) -> None:
        """Log column analysis."""
        self.debug(
            f"Analyzed column",
            column=column,
            column_type=column_type,
            analysis_type=analysis_type
        )
    
    def fact_observed(
        self,
        category: str,
        statement: str,
        statistic: str
    ) -> None:
        """Log an observed fact."""
        self.debug(
            "Observed fact",
            category=category,
            statement=statement[:100],  # Truncate for log
            statistic=statistic
        )
    
    def interpretation_generated(
        self,
        statement: str,
        confidence: str,
        supporting_facts: int
    ) -> None:
        """Log an interpretation."""
        self.debug(
            "Generated interpretation",
            statement=statement[:100],
            confidence=confidence,
            supporting_facts=supporting_facts
        )


def get_logger(
    name: str = "eda_narrator",
    level: int = logging.INFO,
    json_output: bool = False
) -> EDALogger:
    """
    Factory function to create an EDA logger.
    
    Args:
        name: Logger name
        level: Logging level
        json_output: If True, use JSON output format
        
    Returns:
        Configured EDALogger instance
    """
    return EDALogger(name=name, level=level, json_output=json_output)
