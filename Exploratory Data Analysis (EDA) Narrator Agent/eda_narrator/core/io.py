"""
Data I/O Utilities for EDA Narrator Agent

Provides data loading capabilities with format detection and validation.
All operations are logged for reproducibility.
"""

import hashlib
from pathlib import Path
from typing import Optional, Union

import pandas as pd

from eda_narrator.schemas import EDARequest, FileFormat
from eda_narrator.exceptions import DataLoadError, ValidationError
from eda_narrator.core.logging import EDALogger, get_logger


def detect_file_format(file_path: Optional[str]) -> Optional[FileFormat]:
    """
    Detect file format from file extension.
    
    Args:
        file_path: Path to the file
        
    Returns:
        FileFormat enum or None if file_path is None
        
    Raises:
        ValidationError: If file extension is not supported
    """
    if file_path is None:
        return None
    
    path = Path(file_path)
    extension = path.suffix.lower()
    
    format_map = {
        ".csv": FileFormat.CSV,
        ".xlsx": FileFormat.EXCEL,
        ".xls": FileFormat.EXCEL,
        ".json": FileFormat.JSON,
        ".parquet": FileFormat.PARQUET,
        ".pq": FileFormat.PARQUET,
    }
    
    if extension not in format_map:
        raise ValidationError(
            f"Unsupported file format: {extension}",
            details={"file_path": file_path, "supported": list(format_map.keys())}
        )
    
    return format_map[extension]


class DataLoader:
    """
    Loads data from various sources into pandas DataFrames.
    
    Supports CSV, Excel, JSON, and Parquet formats.
    All operations are logged for reproducibility.
    """
    
    def __init__(self, logger: Optional[EDALogger] = None):
        """
        Initialize the data loader.
        
        Args:
            logger: Optional logger instance
        """
        self.logger = logger or get_logger()
    
    def load(self, request: EDARequest) -> pd.DataFrame:
        """
        Load data from an EDA request.
        
        Args:
            request: EDARequest containing data source
            
        Returns:
            Loaded pandas DataFrame
            
        Raises:
            DataLoadError: If data cannot be loaded
        """
        # If DataFrame is provided directly, use it
        if request.data_frame is not None:
            self.logger.info("Using provided DataFrame")
            if not isinstance(request.data_frame, pd.DataFrame):
                raise ValidationError(
                    "data_frame must be a pandas DataFrame",
                    details={"type": type(request.data_frame).__name__}
                )
            return request.data_frame.copy()
        
        # Load from file
        if request.file_path is None:
            raise DataLoadError(
                "No data source provided",
                details={"request_id": request.request_id}
            )
        
        return self.load_file(
            file_path=request.file_path,
            file_format=request.file_format,
            delimiter=request.delimiter,
            encoding=request.encoding,
            header_row=request.header_row,
            sheet_name=request.sheet_name,
        )
    
    def load_file(
        self,
        file_path: str,
        file_format: Optional[FileFormat] = None,
        delimiter: str = ",",
        encoding: str = "utf-8",
        header_row: int = 0,
        sheet_name: Optional[Union[str, int]] = 0,
    ) -> pd.DataFrame:
        """
        Load data from a file.
        
        Args:
            file_path: Path to the file
            file_format: File format (auto-detected if None)
            delimiter: CSV delimiter
            encoding: File encoding
            header_row: Row containing headers
            sheet_name: Sheet name/index for Excel files
            
        Returns:
            Loaded pandas DataFrame
            
        Raises:
            DataLoadError: If file cannot be loaded
        """
        path = Path(file_path)
        
        # Validate file exists
        if not path.exists():
            raise DataLoadError(
                f"File not found: {file_path}",
                details={"file_path": file_path}
            )
        
        # Detect format if not specified
        detected_format = file_format or detect_file_format(file_path)
        
        self.logger.info(
            f"Loading data file",
            file_path=file_path,
            format=detected_format.value if detected_format else "unknown"
        )
        
        try:
            if detected_format == FileFormat.CSV:
                df = pd.read_csv(
                    file_path,
                    delimiter=delimiter,
                    encoding=encoding,
                    header=header_row,
                )
            elif detected_format == FileFormat.EXCEL:
                df = pd.read_excel(
                    file_path,
                    header=header_row,
                    sheet_name=sheet_name,
                )
            elif detected_format == FileFormat.JSON:
                df = pd.read_json(file_path, encoding=encoding)
            elif detected_format == FileFormat.PARQUET:
                df = pd.read_parquet(file_path)
            else:
                raise DataLoadError(
                    f"Unsupported file format: {detected_format}",
                    details={"file_path": file_path}
                )
            
            self.logger.info(
                f"Data loaded successfully",
                rows=len(df),
                columns=len(df.columns)
            )
            
            return df
            
        except pd.errors.EmptyDataError:
            raise DataLoadError(
                "File is empty",
                details={"file_path": file_path}
            )
        except pd.errors.ParserError as e:
            raise DataLoadError(
                f"Failed to parse file: {e}",
                details={"file_path": file_path, "error": str(e)}
            )
        except Exception as e:
            raise DataLoadError(
                f"Failed to load file: {e}",
                details={"file_path": file_path, "error_type": type(e).__name__}
            )
    
    @staticmethod
    def compute_data_hash(df: pd.DataFrame) -> str:
        """
        Compute SHA256 hash of DataFrame for reproducibility verification.
        
        Args:
            df: DataFrame to hash
            
        Returns:
            SHA256 hex digest
        """
        # Convert to bytes in a deterministic way
        data_bytes = pd.util.hash_pandas_object(df).values.tobytes()
        return hashlib.sha256(data_bytes).hexdigest()
