"""
Logging utilities for Insight Validation Agent

Provides structured, auditable logging for all validation operations.
Supports both human-readable and JSON output formats.
"""

import logging
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from functools import wraps


class JsonFormatter(logging.Formatter):
    """JSON log formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields
        if hasattr(record, "extra_fields"):
            log_entry.update(record.extra_fields)
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry)


class ValidationLogger:
    """
    Structured logger for validation operations.
    
    Provides semantic logging methods for validation lifecycle events,
    supporting both human-readable and JSON output formats.
    """
    
    def __init__(
        self,
        name: str = "insight_validation_agent",
        level: int = logging.INFO,
        json_output: bool = False
    ):
        """
        Initialize the validation logger.
        
        Args:
            name: Logger name
            level: Logging level
            json_output: If True, output logs in JSON format
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.json_output = json_output
        
        # Avoid duplicate handlers
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(level)
            
            if json_output:
                handler.setFormatter(JsonFormatter())
            else:
                handler.setFormatter(logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                ))
            
            self.logger.addHandler(handler)
    
    def _log_with_extras(
        self,
        level: int,
        message: str,
        **kwargs: Any
    ) -> None:
        """Log with extra fields."""
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "",
            0,
            message,
            (),
            None
        )
        record.extra_fields = kwargs
        self.logger.handle(record)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """Log info message."""
        if kwargs and self.json_output:
            self._log_with_extras(logging.INFO, message, **kwargs)
        elif kwargs:
            extras = " | ".join(f"{k}={v}" for k, v in kwargs.items())
            self.logger.info(f"{message} | {extras}")
        else:
            self.logger.info(message)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """Log warning message."""
        if kwargs and self.json_output:
            self._log_with_extras(logging.WARNING, message, **kwargs)
        elif kwargs:
            extras = " | ".join(f"{k}={v}" for k, v in kwargs.items())
            self.logger.warning(f"{message} | {extras}")
        else:
            self.logger.warning(message)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """Log error message."""
        if kwargs and self.json_output:
            self._log_with_extras(logging.ERROR, message, **kwargs)
        elif kwargs:
            extras = " | ".join(f"{k}={v}" for k, v in kwargs.items())
            self.logger.error(f"{message} | {extras}")
        else:
            self.logger.error(message)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """Log debug message."""
        if kwargs and self.json_output:
            self._log_with_extras(logging.DEBUG, message, **kwargs)
        elif kwargs:
            extras = " | ".join(f"{k}={v}" for k, v in kwargs.items())
            self.logger.debug(f"{message} | {extras}")
        else:
            self.logger.debug(message)
    
    # Semantic logging methods for validation lifecycle
    
    def validation_start(
        self,
        validation_id: str,
        num_claims: int,
        num_evidence: int
    ) -> None:
        """Log validation start."""
        self.info(
            "Validation started",
            validation_id=validation_id,
            num_claims=num_claims,
            num_evidence=num_evidence
        )
    
    def validation_end(
        self,
        validation_id: str,
        success: bool,
        duration_seconds: float,
        claims_validated: int = 0,
        flags_raised: int = 0
    ) -> None:
        """Log validation end."""
        level = logging.INFO if success else logging.ERROR
        if self.json_output:
            self._log_with_extras(
                level,
                "Validation completed" if success else "Validation failed",
                validation_id=validation_id,
                success=success,
                duration_seconds=round(duration_seconds, 3),
                claims_validated=claims_validated,
                flags_raised=flags_raised
            )
        else:
            status = "completed" if success else "failed"
            self.logger.log(
                level,
                f"Validation {status} | id={validation_id} "
                f"| duration={duration_seconds:.3f}s "
                f"| claims={claims_validated} | flags={flags_raised}"
            )
    
    def claim_evaluation_start(
        self,
        claim_id: str,
        claim_type: str
    ) -> float:
        """Log start of claim evaluation, return start time."""
        self.debug(
            "Evaluating claim",
            claim_id=claim_id,
            claim_type=claim_type
        )
        return time.time()
    
    def claim_evaluation_end(
        self,
        claim_id: str,
        start_time: float,
        support_level: str,
        num_flags: int
    ) -> None:
        """Log end of claim evaluation."""
        duration = time.time() - start_time
        self.debug(
            "Claim evaluation complete",
            claim_id=claim_id,
            duration_ms=round(duration * 1000, 1),
            support_level=support_level,
            flags=num_flags
        )
    
    def evidence_mapping_start(self, claim_id: str) -> float:
        """Log start of evidence mapping."""
        self.debug("Mapping evidence to claim", claim_id=claim_id)
        return time.time()
    
    def evidence_mapping_end(
        self,
        claim_id: str,
        start_time: float,
        matched: int,
        total: int
    ) -> None:
        """Log end of evidence mapping."""
        duration = time.time() - start_time
        self.debug(
            "Evidence mapping complete",
            claim_id=claim_id,
            matched=matched,
            total=total,
            duration_ms=round(duration * 1000, 1)
        )
    
    def flag_raised(
        self,
        claim_id: str,
        flag_type: str,
        severity: str,
        flag_message: str
    ) -> None:
        """Log a raised flag."""
        self.info(
            "Flag raised",
            claim_id=claim_id,
            flag_type=flag_type,
            severity=severity,
            flag_message=flag_message
        )
    
    def step_start(self, step_name: str) -> float:
        """Log start of a processing step, return start time."""
        self.debug(f"Starting step: {step_name}")
        return time.time()
    
    def step_end(self, step_name: str, start_time: float) -> None:
        """Log end of a processing step."""
        duration = time.time() - start_time
        self.debug(
            f"Step complete: {step_name}",
            duration_ms=round(duration * 1000, 1)
        )


def get_logger(
    name: str = "insight_validation_agent",
    level: int = logging.INFO,
    json_output: bool = False
) -> ValidationLogger:
    """
    Get a configured validation logger.
    
    Args:
        name: Logger name
        level: Logging level
        json_output: If True, output logs in JSON format
        
    Returns:
        Configured ValidationLogger instance
    """
    return ValidationLogger(name=name, level=level, json_output=json_output)
