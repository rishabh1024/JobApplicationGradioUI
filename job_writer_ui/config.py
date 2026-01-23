"""
Configuration module for Job Application Writer UI.

This module provides backward compatibility by re-exporting
configuration from the new modular structure (settings, constants, logging_config).

DEPRECATED: This module exists for backward compatibility only.
New code should import directly from settings, constants, or logging_config.
"""

from langgraph_sdk import get_sync_client

from constants import ASSISTANT_ID, DEFAULT_RESUME_PATH
from logging_config import get_logger, log_activity, setup_logging
from settings import settings

# Setup logging on module import
setup_logging()

# Get logger for this module
logger = get_logger(__name__)

# Re-export settings as module-level variables for backward compatibility
LANGGRAPH_API_URL = settings.langgraph_api_url
LANGGRAPH_API_KEY = settings.langgraph_api_key
APP_PORT = settings.app_port

# Initialize LangGraph client
try:
    LANGGRAPH_CLIENT = get_sync_client(
        url=settings.langgraph_api_url, api_key=settings.langgraph_api_key
    )
    logger.info(
        "LangGraph client initialized successfully with URL: %s",
        settings.langgraph_api_url,
    )
except (ValueError, ConnectionError) as error:
    logger.error(
        "Failed to initialize LangGraph client: %s. "
        "Check that LANGGRAPH_API_URL (%s) is correct and the server is running.",
        error,
        settings.langgraph_api_url,
    )
    raise

# Re-export for backward compatibility
__all__ = [
    "ASSISTANT_ID",
    "LANGGRAPH_API_URL",
    "LANGGRAPH_API_KEY",
    "APP_PORT",
    "DEFAULT_RESUME_PATH",
    "LANGGRAPH_CLIENT",
    "logger",
    "log_activity",
]
