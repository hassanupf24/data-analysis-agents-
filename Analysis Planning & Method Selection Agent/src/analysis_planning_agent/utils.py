"""
Utility functions for the Analysis Planning Agent.

Provides logging, validation, and helper functions.
"""

import logging
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime


def setup_logging(
    name: str = "analysis_planning_agent",
    level: int = logging.INFO,
    format_string: Optional[str] = None
) -> logging.Logger:
    """
    Configure logging for the agent.
    
    Args:
        name: Logger name
        level: Logging level
        format_string: Custom format string
    
    Returns:
        Configured logger instance
    """
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Avoid duplicate handlers
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(format_string)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger


def validate_input_data(data: List[Dict[str, Any]]) -> List[str]:
    """
    Validate input data structure.
    
    Returns list of validation errors (empty if valid).
    """
    errors = []
    
    if not data:
        errors.append("Data cannot be empty")
        return errors
    
    if not isinstance(data, list):
        errors.append("Data must be a list of records")
        return errors
    
    if not isinstance(data[0], dict):
        errors.append("Each record must be a dictionary")
        return errors
    
    # Check for consistent keys
    first_keys = set(data[0].keys())
    for i, record in enumerate(data[1:], start=1):
        if set(record.keys()) != first_keys:
            errors.append(f"Inconsistent keys in record {i}")
            break
    
    return errors


def generate_summary(
    objective_category: str,
    n_recommendations: int,
    n_exclusions: int,
    top_method: Optional[str],
    data_gaps: int
) -> str:
    """
    Generate an executive summary of the recommendations.
    
    Returns:
        Summary string
    """
    parts = [
        f"Analysis Planning Report for {objective_category.replace('_', ' ').title()} Analysis.",
    ]
    
    if n_recommendations > 0:
        if top_method:
            parts.append(f"Recommended {n_recommendations} method(s), with {top_method} as the primary recommendation.")
        else:
            parts.append(f"Recommended {n_recommendations} method(s).")
    else:
        parts.append("No suitable methods could be recommended.")
    
    if n_exclusions > 0:
        parts.append(f"Explicitly excluded {n_exclusions} method(s) due to incompatibility.")
    
    if data_gaps > 0:
        parts.append(f"Identified {data_gaps} data gap(s) that should be addressed.")
    
    return " ".join(parts)


def format_prerequisites_checklist(
    items: List[Dict[str, Any]]
) -> str:
    """Format preconditions as a readable checklist."""
    lines = ["## Preconditions Checklist\n"]
    
    for item in items:
        status_icon = {
            "met": "✓",
            "not_met": "✗",
            "uncertain": "?",
            "not_applicable": "-"
        }.get(item.get("status", "uncertain"), "?")
        
        lines.append(f"[{status_icon}] {item.get('item', 'Unknown')}")
        if item.get("action_if_not_met"):
            lines.append(f"    → {item['action_if_not_met']}")
    
    return "\n".join(lines)


def safe_json_serialize(obj: Any) -> Any:
    """
    Safely serialize objects to JSON-compatible types.
    """
    if hasattr(obj, 'dict'):
        return obj.dict()
    elif hasattr(obj, '__dict__'):
        return obj.__dict__
    elif isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, set):
        return list(obj)
    else:
        return str(obj)
