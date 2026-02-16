"""
Logging configuration for AMKIP
Provides structured JSON logging with correlation IDs
"""
import logging
import sys
from pathlib import Path
from typing import Any, Dict
from pythonjsonlogger import jsonlogger
from datetime import datetime

from .config import settings


class CustomJsonFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter with additional fields"""
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]) -> None:
        super().add_fields(log_record, record, message_dict)
        
        # Add timestamp
        log_record['timestamp'] = datetime.utcnow().isoformat()
        
        # Add application info
        log_record['app'] = settings.APP_NAME
        log_record['env'] = settings.APP_ENV
        
        # Add log level
        log_record['level'] = record.levelname
        
        # Add module info
        log_record['module'] = record.module
        log_record['function'] = record.funcName


def setup_logging() -> logging.Logger:
    """
    Setup application logging
    Returns configured logger instance
    """
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Create logger
    logger = logging.getLogger("amkip")
    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Console handler with JSON formatting
    console_handler = logging.StreamHandler(sys.stdout)
    
    if settings.LOG_FORMAT.lower() == "json":
        formatter = CustomJsonFormatter(
            '%(timestamp)s %(level)s %(name)s %(message)s'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    file_handler = logging.FileHandler(log_dir / "amkip.log")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Error file handler
    error_handler = logging.FileHandler(log_dir / "error.log")
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    return logger


# Global logger instance
logger = setup_logging()


def log_function_call(func):
    """Decorator to log function calls"""
    def wrapper(*args, **kwargs):
        logger.info(f"Calling {func.__name__}", extra={
            "function": func.__name__,
            "args_count": len(args),
            "kwargs_count": len(kwargs)
        })
        try:
            result = func(*args, **kwargs)
            logger.info(f"Completed {func.__name__}", extra={
                "function": func.__name__,
                "status": "success"
            })
            return result
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {str(e)}", extra={
                "function": func.__name__,
                "status": "error",
                "error": str(e)
            })
            raise
    return wrapper
