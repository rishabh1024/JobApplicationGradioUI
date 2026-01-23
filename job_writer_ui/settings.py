"""
Settings loader using python-dotenv.

This module provides a thin wrapper around python-dotenv for loading
environment variables from .env files.
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

from constants import ASSISTANT_ID, DEFAULT_APP_PORT, DEFAULT_LANGGRAPH_API_URL


def load_environment() -> None:
    """
    Load environment variables from a `.env` file.

    Searches for .env file in the project root directory and loads
    all environment variables into os.environ.
    """
    # Determine the project root (one level up from this file)
    project_root = Path(__file__).resolve().parent.parent

    # Locate the .env file
    dotenv_path = project_root / ".env"
    if dotenv_path.is_file():
        load_dotenv(dotenv_path)


class Settings:
    """
    Application settings loaded from environment variables.

    This class provides typed access to configuration values with
    sensible defaults from constants.py.
    """

    def __init__(self) -> None:
        """Initialize settings by loading environment variables."""
        load_environment()

        self.assistant_id: str = os.getenv("ASSISTANT_ID", ASSISTANT_ID)
        self.langgraph_api_url: str = os.getenv(
            "LANGGRAPH_API_URL", DEFAULT_LANGGRAPH_API_URL
        ).rstrip("/")
        self.langgraph_api_key: Optional[str] = os.getenv("LANGGRAPH_API_KEY")
        self.app_port: int = int(os.getenv("APP_PORT", str(DEFAULT_APP_PORT)))

    def __repr__(self) -> str:
        """Return string representation of settings."""
        return (
            f"Settings(assistant_id={self.assistant_id!r}, "
            f"langgraph_api_url={self.langgraph_api_url!r}, "
            f"app_port={self.app_port})"
        )


# Global settings instance
settings = Settings()
