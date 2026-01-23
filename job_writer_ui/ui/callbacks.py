"""Helper callbacks that keep Gradio UI logic tidy and testable."""

from typing import Any, Dict, Tuple

import gradio as gr

from api.workflow import cancel_current_run
from utils.validation import validate_form_inputs


def validate_and_toggle_button(
    job_url: str, content_type: str, resume_url: str, email: str
) -> Tuple[Dict[str, Any], str]:
    """Validate form inputs and enable the primary action when valid."""

    is_valid, err_md = validate_form_inputs(
        job_url=job_url,
        content_type=content_type,
        resume_url=resume_url,
        email=email,
    )
    return gr.update(interactive=is_valid), err_md


def handle_cancel_run_click(
    chat_history: list, current_state: Dict[str, Any]
) -> Tuple[list, Dict[str, Any], Dict[str, Any]]:
    """Cancel the active run and add cancellation message to chat."""

    safe_state = current_state or {}
    result = cancel_current_run(safe_state)
    status = result.get("status", "error")

    updated_state = safe_state.copy()
    updated_state.update(result)

    # Ensure history is a proper list of message dicts
    updated_history = list(chat_history) if chat_history else []
    print("Update chat history:", updated_history)
    updated_history.append({"role": "assistant", "content": "Run has been cancelled"})

    # Always return: (chatbot, state, cancel_btn)
    return (
        updated_history,
        updated_state,
        gr.update(visible=False) if status == "cancelled" else gr.update(visible=True),
    )


def show_copy_textbox() -> Dict[str, Any]:
    """Reveal the copy textbox after it has been populated."""

    return gr.update(visible=True)


def reset_review_sections() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Ensure feedback is visible and action buttons hidden on reset."""

    return gr.update(visible=True), gr.update(visible=False)
