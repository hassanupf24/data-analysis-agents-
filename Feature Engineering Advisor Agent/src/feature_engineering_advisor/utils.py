import logging
import sys
from typing import Optional

def setup_logger(name: str = "FeatureEngineeringAdvisor", level: int = logging.INFO) -> logging.Logger:
    """
    Sets up a logger with a specific format and level.
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        logger.setLevel(level)
        
        # Create console handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    return logger

def get_df_hash(df) -> str:
    """
    Returns a hash of the dataframe for reproducibility/tracking purposes. 
    Using a simplified approach: shape + column names + first few rows hash.
    For large data, a full hash is expensive.
    """
    import hashlib
    import pandas as pd
    
    # Create a string representation of critical metadata
    meta = f"{df.shape}-{list(df.columns)}-{df.head(1).to_string()}"
    return hashlib.md5(meta.encode()).hexdigest()
