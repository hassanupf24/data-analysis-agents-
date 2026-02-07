import logging
import sys
from abc import ABC, abstractmethod
from typing import Any, Dict

# Setup simple logger
def setup_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger

class BaseAgent(ABC):
    def __init__(self, name: str):
        self.name = name
        self.logger = setup_logger(name)
        self.logger.info(f"Initializing {name}")

    @abstractmethod
    def run(self, *args, **kwargs) -> Any:
        """
        Main execution method. Must be implemented by subclasses.
        Should reflect strict input/output contracts.
        """
        pass

    def log_input(self, inputs: Dict[str, Any]):
        self.logger.info(f"Input received: {list(inputs.keys())}")
        # In a real system, we might serialize/trace inputs here

    def log_output(self, output: Any):
        self.logger.info("Task completed successfully")
        # In a real system, we might validate output against schema here
