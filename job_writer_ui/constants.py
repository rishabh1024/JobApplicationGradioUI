"""
Application constants for Job Application Writer UI.

This module contains all static configuration values used throughout the application.
All constants are immutable and should not be modified at runtime.
"""

from typing import Final

# LangGraph Configuration
ASSISTANT_ID: Final[str] = "job_app_graph"
"""Default assistant ID for LangGraph workflow."""

DEFAULT_LANGGRAPH_API_URL: Final[str] = (
    "https://rishabh2095-agentworkflowjobapplications.hf.space"
)
"""Default LangGraph API URL if not provided via environment."""

# Application Settings
DEFAULT_APP_PORT: Final[int] = 7865
"""Default port for the Gradio application server."""

# Resume Configuration
DEFAULT_RESUME_PATH: Final[str] = (
    "https://huggingface.co/datasets/Rishabh2095/"
    "resume-file-dataset/resolve/main/resume.pdf"
)
"""Default resume URL used when user doesn't provide one."""

# Content Type Options
CONTENT_TYPE_CHOICES: Final[list[str]] = [
    "cover_letter",
    "bullets",
    "linkedin_note",
]
"""Available content generation types for the application."""

# Gradio Configuration
MAX_QUEUE_SIZE: Final[int] = 10
"""Maximum number of concurrent requests in Gradio queue."""

DEFAULT_CONCURRENCY_LIMIT: Final[int] = 2
"""Default concurrency limit for Gradio queue processing."""

CHATBOT_HEIGHT: Final[int] = 500
"""Height in pixels for the chatbot component."""

FEEDBACK_TEXTAREA_LINES: Final[int] = 3
"""Number of lines in the feedback textarea."""
