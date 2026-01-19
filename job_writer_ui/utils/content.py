"""
Content extraction and file operations.

This module provides functions for extracting content from chat history
and creating downloadable files.
"""

import tempfile
from datetime import datetime
from typing import Any, Dict, List

# Content type mapping for file naming
CONTENT_TYPE_MAP = {
    "cover_letter": "cover_letter",
    "bullets": "bullets",
    "linkedin_note": "linkedin_note",
}

# Default content type
DEFAULT_CONTENT_TYPE = "content"

# Content extraction markers
CONTENT_START_MARKER = "---\n\n"
CONTENT_END_MARKER = "\n\n---"

# Default content fallback
DEFAULT_CONTENT = "No content available."


def _get_last_assistant_message_content(
    chat_history: List[Any], message_index: int = -1
) -> str:
    """
    Get assistant message content from either messages-style or
    legacy tuple-style chat history.
    """
    if not chat_history:
        return ""

    # Messages format: list of dicts with role/content
    if isinstance(chat_history[0], dict):
        # Use explicit index if provided, otherwise search from the end
        history = chat_history
        if 0 <= message_index < len(history):
            candidates = [history[message_index]]
        else:
            candidates = reversed(history)
        for msg in candidates:
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                return msg.get("content") or ""
        return ""

    # Legacy [[user, assistant], ...] format
    try:
        target_message = (
            chat_history[message_index][1]
            if chat_history[message_index][1]
            else ""
        )
    except (IndexError, KeyError, TypeError):
        return ""

    return target_message or ""


def extract_message_content(chat_history: List[Any], message_index: int = -1) -> str:
    """
    Extract content from a specific message for clipboard.

    Args:
        chat_history: Current chat history
        message_index: Index of message to extract (-1 for last message)

    Returns:
        Content string extracted from message
    """
    target_message = _get_last_assistant_message_content(
        chat_history, message_index=message_index
    )
    if not target_message:
        return ""

    # Extract content between markdown separators if present
    content_start = target_message.find(CONTENT_START_MARKER) + len(
        CONTENT_START_MARKER
    )
    content_end = target_message.rfind(CONTENT_END_MARKER)

    if content_start > len(CONTENT_START_MARKER) - 1 and content_end > content_start:
        return target_message[content_start:content_end]

    return target_message


def download_content_as_file(chat_history: List, state: Dict) -> str:
    """
    Create downloadable file from last message content.

    Args:
        chat_history: Current chat history
        state: Current state dict (contains content_type)

    Returns:
        Path to temporary file created for download

    Raises:
        OSError: If file creation fails
    """
    content = extract_message_content(chat_history)
    if not content:
        content = DEFAULT_CONTENT

    # Get content_type from state
    content_type = state.get("content_type", DEFAULT_CONTENT_TYPE)

    # Generate suffix based on content type
    type_str = CONTENT_TYPE_MAP.get(content_type, DEFAULT_CONTENT_TYPE)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = f"_{type_str}_{timestamp}.txt"

    # Create temporary file with descriptive suffix
    try:
        temp_file = tempfile.NamedTemporaryFile(mode="w", suffix=suffix, delete=False)
        temp_file.write(content)
        temp_file.close()
        return temp_file.name
    except OSError as error:
        raise OSError(f"Failed to create download file: {error}") from error
