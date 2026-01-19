"""
Configuration module for Job Application Writer UI.

This module handles:
- Logging configuration
- Environment variable loading
- Application constants
- LangGraph client initialization
"""

import logging
import os
from typing import Optional

from dotenv import load_dotenv
from langgraph_sdk import get_sync_client

# Logging configuration
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# File handler for logging to file
log_file_path = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "logs", "app.log"
)
file_handler = logging.FileHandler(log_file_path)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(
    logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
)
logger.addHandler(file_handler)


def log_activity(message: str, **kwargs):
    """Log a structured activity message.

    Args:
        message: Main log message.
        **kwargs: Additional context such as thread_id, run_id, etc.
    """
    if kwargs:
        context = " | ".join(f"{key}={value}" for key, value in kwargs.items())
        logger.info(f"{message} | {context}")
    else:
        logger.info(message)


# Load environment variables
load_dotenv()

# Configuration constants
ASSISTANT_ID = os.getenv("ASSISTANT_ID", "job_app_graph")
LANGGRAPH_API_URL = os.getenv(
    "LANGGRAPH_API_URL", "https://rishabh2095-agentworkflowjobapplications.hf.space"
).rstrip("/")
LANGGRAPH_API_KEY: Optional[str] = os.getenv("LANGGRAPH_API_KEY")
APP_PORT = int(os.getenv("APP_PORT", "7865"))

# Default resume path
DEFAULT_RESUME_PATH = (
    "https://huggingface.co/datasets/Rishabh2095/"
    "resume-file-dataset/resolve/main/resume.pdf"
)

# Initialize LangGraph client
try:
    LANGGRAPH_CLIENT = get_sync_client(url=LANGGRAPH_API_URL, api_key=LANGGRAPH_API_KEY)
    logger.info(
        "LangGraph client initialized successfully with URL: %s", LANGGRAPH_API_URL
    )
except (ValueError, ConnectionError) as error:
    logger.error(
        "Failed to initialize LangGraph client: %s. "
        "Check that LANGGRAPH_API_URL (%s) is correct and the server is running.",
        error,
        LANGGRAPH_API_URL,
    )
    raise
