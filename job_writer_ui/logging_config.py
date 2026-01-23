"""
Logging configuration for Job Writer UI.

This module provides centralized logging configuration using
logging.config.dictConfig for consistent logging across the application.
"""

import logging
import logging.config
import os
from pathlib import Path
from typing import Any, Dict


def get_log_file_path() -> str:
    """
    Get the absolute path to the application log file.

    Returns:
        str: Absolute path to app.log in the logs directory.
    """
    log_file_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "logs", "app.log"
    )

    # Ensure logs directory exists
    log_dir = os.path.dirname(log_file_path)
    Path(log_dir).mkdir(parents=True, exist_ok=True)

    return log_file_path


def get_logging_config() -> Dict[str, Any]:
    """
    Build and return a logging configuration dictionary.

    Returns:
        dict: Configuration for `logging.config.dictConfig`.
    """
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "level": "INFO",
            },
            "file": {
                "class": "logging.FileHandler",
                "filename": get_log_file_path(),
                "formatter": "standard",
                "level": "INFO",
            },
        },
        "loggers": {
            "job_writer_ui": {
                "handlers": ["console", "file"],
                "level": "INFO",
                "propagate": False,
            },
        },
        "root": {
            "handlers": ["console", "file"],
            "level": "INFO",
        },
    }


def setup_logging() -> None:
    """
    Configure logging for the application.

    This function should be called once at application startup.
    """
    config = get_logging_config()
    logging.config.dictConfig(config)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.

    Args:
        name: Name of the logger (typically __name__).

    Returns:
        logging.Logger: Configured logger instance.
    """
    return logging.getLogger(name)


def log_activity(message: str, **kwargs: Any) -> None:
    """
    Log a structured activity message.

    Args:
        message: Main log message.
        **kwargs: Additional context such as thread_id, run_id, etc.
    """
    logger = get_logger("job_writer_ui")

    if kwargs:
        context = " | ".join(f"{key}={value}" for key, value in kwargs.items())
        logger.info(f"{message} | {context}")
    else:
        logger.info(message)
