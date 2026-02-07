"""
Data I/O utilities for the Data Quality Auditor Agent.

Provides consistent, deterministic data loading with format detection
and error handling.
"""

import os
from pathlib import Path
from typing import Optional, Union
import hashlib

import pandas as pd

from data_quality_auditor.schemas import FileFormat, AuditRequest
from data_quality_auditor.exceptions import (
    FileNotFoundError,
    FileFormatError,
    FileParseError,
)
from data_quality_auditor.core.logging import AuditLogger


# File extension to format mapping
EXTENSION_FORMAT_MAP = {
    ".csv": FileFormat.CSV,
    ".tsv": FileFormat.CSV,  # TSV is CSV with tab delimiter
    ".txt": FileFormat.CSV,  # Assume delimited text
    ".xlsx": FileFormat.EXCEL,
    ".xls": FileFormat.EXCEL,
    ".json": FileFormat.JSON,
    ".parquet": FileFormat.PARQUET,
    ".pq": FileFormat.PARQUET,
}


def detect_file_format(file_path: str) -> FileFormat:
    """
    Detect file format from file extension.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Detected FileFormat enum value
        
    Raises:
        FileFormatError: If format cannot be detected
    """
    path = Path(file_path)
    extension = path.suffix.lower()
    
    if extension in EXTENSION_FORMAT_MAP:
        return EXTENSION_FORMAT_MAP[extension]
    
    raise FileFormatError(
        f"Cannot detect file format from extension: {extension}",
        details={"file_path": file_path, "extension": extension}
    )


class DataLoader:
    """
    Deterministic data loader with format detection and validation.
    
    Supports CSV, Excel, JSON, and Parquet formats.
    """
    
    def __init__(self, logger: Optional[AuditLogger] = None):
        """
        Initialize the data loader.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger
    
    def _log(self, level: str, message: str, **kwargs) -> None:
        """Log if logger is available."""
        if self.logger:
            getattr(self.logger, level)(message, **kwargs)
    
    def load(self, request: AuditRequest) -> pd.DataFrame:
        """
        Load data from file or use provided DataFrame.
        
        Args:
            request: Audit request containing data source info
            
        Returns:
            Loaded pandas DataFrame
            
        Raises:
            FileNotFoundError: If file doesn't exist
            FileFormatError: If format is unsupported
            FileParseError: If file cannot be parsed
        """
        # If DataFrame is provided directly, use it
        if request.data_frame is not None:
            self._log("info", "Using provided DataFrame")
            if isinstance(request.data_frame, pd.DataFrame):
                return request.data_frame
            raise FileParseError(
                "data_frame must be a pandas DataFrame",
                details={"type": type(request.data_frame).__name__}
            )
        
        # Load from file
        file_path = request.file_path
        if not file_path:
            raise FileParseError("No data source provided")
        
        # Check file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(
                f"File not found: {file_path}",
                details={"file_path": file_path}
            )
        
        # Detect or use specified format
        file_format = request.file_format
        if file_format is None:
            file_format = detect_file_format(file_path)
        
        self._log(
            "info",
            f"Loading file: {file_path}",
            format=file_format.value,
            encoding=request.encoding
        )
        
        # Load based on format
        try:
            if file_format == FileFormat.CSV:
                return self._load_csv(request)
            elif file_format == FileFormat.EXCEL:
                return self._load_excel(request)
            elif file_format == FileFormat.JSON:
                return self._load_json(request)
            elif file_format == FileFormat.PARQUET:
                return self._load_parquet(request)
            else:
                raise FileFormatError(
                    f"Unsupported file format: {file_format}",
                    details={"format": file_format.value}
                )
        except pd.errors.EmptyDataError as e:
            raise FileParseError(
                "File is empty or contains no data",
                details={"file_path": file_path, "error": str(e)}
            )
        except pd.errors.ParserError as e:
            raise FileParseError(
                f"Failed to parse file: {e}",
                details={"file_path": file_path, "error": str(e)}
            )
        except Exception as e:
            if isinstance(e, (FileNotFoundError, FileFormatError, FileParseError)):
                raise
            raise FileParseError(
                f"Unexpected error loading file: {e}",
                details={"file_path": file_path, "error_type": type(e).__name__}
            )
    
    def _load_csv(self, request: AuditRequest) -> pd.DataFrame:
        """Load CSV file."""
        return pd.read_csv(
            request.file_path,
            delimiter=request.delimiter,
            encoding=request.encoding,
            header=request.header_row,
            low_memory=False,  # Avoid mixed type warnings
            na_values=["", "NA", "N/A", "null", "NULL", "None", "none"],
            keep_default_na=True,
        )
    
    def _load_excel(self, request: AuditRequest) -> pd.DataFrame:
        """Load Excel file."""
        return pd.read_excel(
            request.file_path,
            sheet_name=request.sheet_name,
            header=request.header_row,
            na_values=["", "NA", "N/A", "null", "NULL", "None", "none"],
        )
    
    def _load_json(self, request: AuditRequest) -> pd.DataFrame:
        """Load JSON file."""
        return pd.read_json(
            request.file_path,
            encoding=request.encoding,
        )
    
    def _load_parquet(self, request: AuditRequest) -> pd.DataFrame:
        """Load Parquet file."""
        return pd.read_parquet(request.file_path)
    
    @staticmethod
    def compute_data_hash(df: pd.DataFrame) -> str:
        """
        Compute a deterministic hash of the DataFrame for reproducibility.
        
        Args:
            df: Input DataFrame
            
        Returns:
            SHA256 hash string
        """
        # Convert to bytes in a deterministic way
        # Use pickle protocol 4 for consistency
        import pickle
        data_bytes = pickle.dumps(
            df.to_dict(orient="list"),
            protocol=4
        )
        return hashlib.sha256(data_bytes).hexdigest()
    
    @staticmethod
    def get_file_hash(file_path: str) -> str:
        """
        Compute SHA256 hash of the file contents.
        
        Args:
            file_path: Path to file
            
        Returns:
            SHA256 hash string
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
