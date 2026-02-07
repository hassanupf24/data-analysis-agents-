"""
Logging utilities for Visualization Recommendation & Validation Agent.

Provides structured logging with optional JSON output for 
reproducibility and debugging.
"""

import logging
import json
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class AgentLogger:
    """
    Structured logger for the visualization advisor agent.
    
    Supports both human-readable and JSON output formats.
    """
    
    def __init__(
        self,
        name: str = "visualization_advisor",
        level: int = logging.INFO,
        json_output: bool = False
    ):
        """
        Initialize the agent logger.
        
        Args:
            name: Logger name for identification
            level: Logging level (DEBUG, INFO, etc.)
            json_output: If True, output structured JSON logs
        """
        self.name = name
        self.json_output = json_output
        
        # Create underlying logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(level)
            
            if json_output:
                formatter = logging.Formatter('%(message)s')
            else:
                formatter = logging.Formatter(
                    '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S'
                )
            
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def _format_message(
        self,
        level: str,
        message: str,
        **kwargs
    ) -> str:
        """Format message with optional JSON output."""
        if self.json_output:
            log_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": level,
                "logger": self.name,
                "message": message,
                **kwargs
            }
            return json.dumps(log_entry)
        else:
            if kwargs:
                extras = " | ".join(f"{k}={v}" for k, v in kwargs.items())
                return f"{message} | {extras}"
            return message
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        formatted = self._format_message("DEBUG", message, **kwargs)
        self.logger.debug(formatted)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        formatted = self._format_message("INFO", message, **kwargs)
        self.logger.info(formatted)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        formatted = self._format_message("WARNING", message, **kwargs)
        self.logger.warning(formatted)
    
    def error(self, message: str, **kwargs) -> None:
        """Log error message."""
        formatted = self._format_message("ERROR", message, **kwargs)
        self.logger.error(formatted)
    
    def recommendation_start(
        self,
        request_id: Optional[str] = None,
        intent: str = "",
        column_count: int = 0
    ) -> None:
        """Log the start of a recommendation request."""
        self.info(
            "Recommendation request started",
            request_id=request_id or "N/A",
            intent=intent,
            column_count=column_count
        )
    
    def recommendation_end(
        self,
        request_id: Optional[str] = None,
        success: bool = True,
        duration_seconds: float = 0.0,
        recommendation_count: int = 0
    ) -> None:
        """Log the end of a recommendation request."""
        level_fn = self.info if success else self.error
        level_fn(
            "Recommendation request completed",
            request_id=request_id or "N/A",
            success=success,
            duration_seconds=round(duration_seconds, 3),
            recommendation_count=recommendation_count
        )
    
    def validation_start(
        self,
        request_id: Optional[str] = None,
        chart_type: str = ""
    ) -> None:
        """Log the start of a validation request."""
        self.info(
            "Validation request started",
            request_id=request_id or "N/A",
            chart_type=chart_type
        )
    
    def validation_end(
        self,
        request_id: Optional[str] = None,
        success: bool = True,
        is_valid: bool = True,
        issue_count: int = 0,
        duration_seconds: float = 0.0
    ) -> None:
        """Log the end of a validation request."""
        level_fn = self.info if success else self.error
        level_fn(
            "Validation request completed",
            request_id=request_id or "N/A",
            success=success,
            is_valid=is_valid,
            issue_count=issue_count,
            duration_seconds=round(duration_seconds, 3)
        )
    
    def check_start(self, check_name: str) -> float:
        """Log and time a specific check. Returns start time."""
        self.debug(f"Starting check: {check_name}")
        return time.time()
    
    def check_end(
        self,
        check_name: str,
        start_time: float,
        issues: int = 0
    ) -> None:
        """Log completion of a check with duration."""
        duration = time.time() - start_time
        self.debug(
            f"Completed check: {check_name}",
            duration_seconds=round(duration, 3),
            issues_found=issues
        )


def get_logger(
    name: str = "visualization_advisor",
    level: int = logging.INFO,
    json_output: bool = False
) -> AgentLogger:
    """
    Factory function to get a configured agent logger.
    
    Args:
        name: Logger name
        level: Logging level
        json_output: Whether to output JSON-formatted logs
        
    Returns:
        Configured AgentLogger instance
    """
    return AgentLogger(name=name, level=level, json_output=json_output)
