"""
UI event handlers.

This module provides handler functions that wrap workflow functions
with UI logic for chat interface formatting and event handling.

It is written against the Gradio Chatbot \"messages\" format, but remains
backwards-compatible with legacy tuple-style histories.
"""

from typing import Any, Dict, Generator, List, Tuple, Union

import gradio as gr

from api.workflow import resume_with_feedback, start_generation
from utils.formatters import extract_content_from_result, format_draft_message

# Error message templates
ERROR_MESSAGE_TEMPLATE = (
    "Error: {error_msg}\n\nPlease try again or start a new session."
)
UNEXPECTED_ERROR_MESSAGE = "Error: Unexpected response format. Please try again."

# Processing messages
PROCESSING_MESSAGE = "Analyzing job posting and resume. This will take a moment..."
FEEDBACK_PROCESSING_MESSAGE = "Processing your feedback and revising the content..."
APPROVED_MESSAGE = "Content approved."


ChatHistory = List[Any]


def _to_messages(history: Union[None, ChatHistory]) -> ChatHistory:
    """
    Normalize chat history to Gradio \"messages\" format:
    List[Dict[str, Any]] with \"role\" and \"content\" keys.

    Supports legacy tuple/list format: [[user, assistant], ...].
    """
    if not history:
        return []

    # Already messages format
    if isinstance(history[0], dict) and "role" in history[0]:
        return history

    # Legacy [[user, assistant], ...] format
    messages: ChatHistory = []
    for pair in history:
        if isinstance(pair, (list, tuple)) and len(pair) == 2:
            user, assistant = pair
            if user:
                messages.append({"role": "user", "content": user})
            if assistant:
                messages.append({"role": "assistant", "content": assistant})
    return messages


def _replace_last_assistant_content(
    messages: ChatHistory, new_content: str
) -> ChatHistory:
    """
    Replace the content of the last assistant message in a messages-style history.
    If none is found, append a new assistant message.
    """
    if not messages:
        return [{"role": "assistant", "content": new_content}]

    for idx in range(len(messages) - 1, -1, -1):
        msg = messages[idx]
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            updated = messages.copy()
            updated[idx] = {"role": "assistant", "content": new_content}
            return updated

    # If we didn't find an assistant message, append one
    return messages + [{"role": "assistant", "content": new_content}]


def _get_last_assistant_content(messages: ChatHistory) -> str:
    """
    Get the content of the last assistant message from either messages-style
    or legacy tuple-style history.
    """
    if not messages:
        return ""

    # Messages format
    if isinstance(messages[-1], dict):
        for msg in reversed(messages):
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                return msg.get("content") or ""
        return ""

    # Legacy [[user, assistant], ...] format
    last = messages[-1]
    if isinstance(last, (list, tuple)) and len(last) == 2:
        return last[1] or ""
    return ""


def show_chat_interface(
    chat_history: ChatHistory, state: Dict[str, Any], content_type: str
) -> Tuple[ChatHistory, Dict[str, Any], Dict, Dict, Dict, Dict]:
    """
    Show chat interface and display processing message.

    Args:
        chat_history: Current chat history
        state: Current state dict
        content_type: Type of content to generate

    Returns:
        Tuple of (updated_chat_history with processing message, updated_state,
                 form_visibility, chat_visibility, send_btn_update, approve_btn_update)
    """
    # Normalize to messages format and add processing message
    messages = _to_messages(chat_history)
    new_history: ChatHistory = messages + [
        {"role": "assistant", "content": PROCESSING_MESSAGE}
    ]

    # Store content_type in state
    updated_state = state.copy()
    updated_state["content_type"] = content_type

    # Transition to chat phase
    form_visibility = gr.update(visible=False)
    chat_visibility = gr.update(visible=True)

    # Disable feedback + approve while generation runs
    send_btn_update = gr.update(interactive=False)
    approve_btn_update = gr.update(interactive=False)

    return (
        new_history,
        updated_state,
        form_visibility,
        chat_visibility,
        send_btn_update,
        approve_btn_update,
    )


def execute_workflow(
    job_url: str,
    content_type: str,
    resume_url: str,
    chat_history: ChatHistory,
    state: Dict[str, Any],
) -> Generator[Tuple[ChatHistory, Dict[str, Any], Dict, Dict, Dict], None, None]:
    """
    Execute workflow and stream updates to chat interface.

    Args:
        job_url: Job posting URL
        content_type: Type of content to generate
        resume_url: Resume file URL (optional)
        chat_history: Current chat history (with processing message)
        state: Current state dict

    Yields:
        Tuple of (updated_chat_history, updated_state, send_btn_update,
                  approve_btn_update, cancel_btn_update)
    """
    messages = _to_messages(chat_history)

    # Stream from start_generation
    for result_dict, updated_state in start_generation(
        job_url, content_type, state, resume_url
    ):
        # Convert response to chat format
        new_history = messages.copy()
        send_btn_update = gr.update(interactive=False)
        approve_btn_update = gr.update(interactive=False)

        if result_dict.get("error"):
            error_msg = result_dict.get(
                "details", result_dict.get("error", "Unknown error")
            )
            error_content = ERROR_MESSAGE_TEMPLATE.format(error_msg=error_msg)
            new_history = _replace_last_assistant_content(new_history, error_content)
        elif result_dict.get("status") == "streaming":
            # Show streaming status message
            streaming_msg = result_dict.get("message", "Processing...")
            new_history = _replace_last_assistant_content(new_history, streaming_msg)
        elif result_dict.get("status") == "interrupted":
            draft = result_dict.get("draft", "")
            formatted_draft = format_draft_message(draft, status="draft")
            new_history = _replace_last_assistant_content(new_history, formatted_draft)
            send_btn_update = gr.update(interactive=True)
            approve_btn_update = gr.update(interactive=True)
        elif result_dict.get("status") == "completed":
            result = result_dict.get("result", "")
            content = extract_content_from_result(result)
            formatted_content = format_draft_message(content, status="final")
            new_history = _replace_last_assistant_content(
                new_history, formatted_content
            )
            send_btn_update = gr.update(interactive=True)
            approve_btn_update = gr.update(interactive=True)
        else:
            new_history = _replace_last_assistant_content(
                new_history, UNEXPECTED_ERROR_MESSAGE
            )

        # Make cancel button visible if there's a run_id in state
        cancel_btn_update = gr.update(visible=bool(updated_state.get("run_id")))

        yield (
            new_history,
            updated_state,
            send_btn_update,
            approve_btn_update,
            cancel_btn_update,
        )


def handle_feedback(
    chat_history: ChatHistory, feedback_text: str, state: Dict[str, Any]
) -> Generator[Tuple[ChatHistory, str, Dict[str, Any], Dict], None, None]:
    """
    Handle user feedback and stream updates to chat.

    Args:
        chat_history: Current chat history
        feedback_text: User feedback text
        state: Current state dict

    Yields:
        Tuple of (updated_chat_history, cleared_feedback, updated_state,
                  cancel_btn_update)
    """
    messages = _to_messages(chat_history)

    # Step 1: Add user feedback message
    feedback_content = feedback_text.strip()
    if feedback_content:
        messages = messages + [{"role": "user", "content": feedback_content}]

    # Step 2: Add processing message
    new_history = messages + [
        {"role": "assistant", "content": FEEDBACK_PROCESSING_MESSAGE}
    ]

    # Step 3: Stream from resume_with_feedback
    for result_dict, updated_state in resume_with_feedback(feedback_text, state):
        # Convert response to chat format
        current_history = new_history.copy()

        if result_dict.get("error"):
            error_msg = result_dict.get(
                "details", result_dict.get("error", "Unknown error")
            )
            error_content = ERROR_MESSAGE_TEMPLATE.format(error_msg=error_msg)
            current_history = _replace_last_assistant_content(
                current_history, error_content
            )
        elif result_dict.get("status") == "streaming":
            # Show streaming status message
            streaming_msg = result_dict.get("message", "Processing...")
            current_history = _replace_last_assistant_content(
                current_history, streaming_msg
            )
        elif result_dict.get("status") == "completed":
            result = result_dict.get("result", "")
            content = extract_content_from_result(result)
            formatted_content = format_draft_message(content, status="final")
            current_history = _replace_last_assistant_content(
                current_history, formatted_content
            )
        else:
            current_history = _replace_last_assistant_content(
                current_history, UNEXPECTED_ERROR_MESSAGE
            )

        # Update cancel button visibility based on whether there's an active run_id
        cancel_btn_update = gr.update(visible=bool(updated_state.get("run_id")))

        yield current_history, "", updated_state, cancel_btn_update


def approve_final_content(
    chat_history: ChatHistory, state: Dict[str, Any]
) -> Tuple[ChatHistory, Dict, Dict]:
    """
    Mark content as approved and show confirmation.

    Args:
        chat_history: Current chat history
        state: Current state dict

    Returns:
        Tuple of (updated_chat_history, feedback_visibility, action_visibility)
    """
    # Content extraction markers
    content_start_marker = "---\n\n"
    content_end_marker = "\n\n---"

    messages = _to_messages(chat_history)

    # Extract last assistant message and mark as approved
    last_message = _get_last_assistant_content(messages)
    if last_message:
        # Replace status with "Approved" if it's a draft message
        if "**Draft**" in last_message or "**Final Version**" in last_message:
            content_start = last_message.find(content_start_marker) + len(
                content_start_marker
            )
            content_end = last_message.rfind(content_end_marker)
            if (
                content_start > len(content_start_marker) - 1
                and content_end > content_start
            ):
                content = last_message[content_start:content_end]
                approved_message = format_draft_message(content, status="approved")
                new_history = _replace_last_assistant_content(
                    messages, approved_message
                )
            else:
                new_history = messages + [
                    {"role": "assistant", "content": APPROVED_MESSAGE}
                ]
        else:
            new_history = messages + [
                {"role": "assistant", "content": APPROVED_MESSAGE}
            ]
    else:
        new_history = messages + [{"role": "assistant", "content": APPROVED_MESSAGE}]

    # Hide feedback input after approval and show action buttons
    feedback_visibility = gr.update(visible=False)
    action_visibility = gr.update(visible=True)

    return new_history, feedback_visibility, action_visibility
