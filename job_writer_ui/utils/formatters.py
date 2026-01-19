"""
Message formatting utilities.

This module provides functions for formatting content and messages
for display in the chat interface.
"""

from typing import Any

# Status label mapping
STATUS_LABELS = {
    "draft": "Draft",
    "final": "Final Version",
    "approved": "Approved",
}

# Default status
DEFAULT_STATUS = "Draft"

# Message templates
FEEDBACK_PROMPT = "*You can provide feedback below or approve this version.*"


def format_draft_message(draft_content: str, status: str = DEFAULT_STATUS) -> str:
    """
    Format draft content for chat display.

    Args:
        draft_content: The draft content to display
        status: Status label ("draft", "final", "approved")

    Returns:
        Formatted message string with markdown formatting
    """
    status_label = STATUS_LABELS.get(status, DEFAULT_STATUS)

    return f"""**{status_label}**

---

{draft_content}

---

{FEEDBACK_PROMPT}"""


def extract_content_from_result(result: Any) -> str:
    """
    Extract content string from result dict or object.

    Attempts to extract content from various result structures
    returned by the workflow.

    Args:
        result: Result dict or string from workflow

    Returns:
        Content string extracted from result structure
    """
    if isinstance(result, str):
        return result

    if isinstance(result, dict):
        # Try common result keys
        if "content" in result:
            return str(result["content"])

        if "text" in result:
            return str(result["text"])

        if "output_data" in result:
            output = result["output_data"]
            if isinstance(output, str):
                return output
            if isinstance(output, dict) and "content" in output:
                return str(output["content"])

        # Return string representation of entire dict if no specific key found
        return str(result)

    return str(result)
