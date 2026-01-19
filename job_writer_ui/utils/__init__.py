"""
Utility modules for Job Application Writer UI.

This package provides:
- Message formatting utilities
- Content extraction and file operations
- State management helpers
"""

from utils.content import download_content_as_file, extract_message_content
from utils.formatters import extract_content_from_result, format_draft_message
from utils.state import reset_session

__all__ = [
    "download_content_as_file",
    "extract_content_from_result",
    "extract_message_content",
    "format_draft_message",
    "reset_session",
]
