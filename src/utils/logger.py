import logging
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from config.stream_config import StreamConfig


class PipelineLogger:
    """
    Centralized logging for Part 1 - Stream Ingestion.
    Provides both console and file logging with structured format.
    """
    
    def __init__(self, name: str, config: StreamConfig):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(config.log_level)
        self.logger.handlers = []  # Clear existing handlers
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            '%(levelname)s | %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler
        log_file = Path(config.log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        self.logger.addHandler(file_handler)
    
    def info(self, message: str):
        self.logger.info(message)
    
    def debug(self, message: str):
        self.logger.debug(message)
    
    def warning(self, message: str):
        self.logger.warning(message)
    
    def error(self, message: str, exc_info=False):
        self.logger.error(message, exc_info=exc_info)
    
    def critical(self, message: str, exc_info=False):
        self.logger.critical(message, exc_info=exc_info)


def get_logger(name: str, config: StreamConfig) -> PipelineLogger:
    # Factory function to get logger instance.
    return PipelineLogger(name, config)
