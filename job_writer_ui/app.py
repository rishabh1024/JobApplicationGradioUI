"""
Main application entry point for Job Application Writer UI.

This module initializes the Gradio interface, creates UI components,
and wires event handlers. All business logic is delegated to specialized
modules (api, ui, utils).
"""

# Third-party imports
import gradio as gr
import os

# Local application imports
from config import APP_PORT, log_activity
from static.js import CUSTOM_JS
from api.workflow import cancel_current_run
from ui.handlers import (
    approve_final_content,
    execute_workflow,
    handle_feedback,
    show_chat_interface,
)
from utils.content import download_content_as_file, extract_message_content
from utils.state import reset_session
from utils.validation import validate_form_inputs

# ============================================================================
# Gradio UI Definition
# ============================================================================

# Get the absolute path to the CSS file
_css_path = os.path.join(os.path.dirname(__file__), "static", "custom.css")

with gr.Blocks(
    title="Job Application Assistant",
    theme=gr.themes.Soft(),
    css_paths=[_css_path],
    head=f"<script>{CUSTOM_JS}</script>",
) as demo:
    state = gr.State(value={})

    # Phase 1: Form Interface
    with gr.Group(visible=True) as form_phase:
        with gr.Row(elem_classes=["container", "section"]):
            with gr.Column(scale=1, elem_classes=["form-container", "card"]):
                gr.Markdown(
                    """
                    <div class="page-header">
                      <h1 class="page-title">Job Application Writer</h1>
                      <p class="helper-text">
                        Generate personalized job application content from a job posting URL.
                      </p>
                    </div>
                    """
                )
                job_url = gr.Textbox(
                    label="Job Posting URL",
                    placeholder="https://example.com/job-posting",
                    lines=1,
                )
                email = gr.Textbox(
                    label="Email ID",
                    placeholder="you@example.com",
                    lines=1,
                )
                resume_url = gr.Textbox(
                    label="Resume File URL",
                    placeholder="https://example.com/resume.pdf",
                    lines=1,
                    info=(
                        "URL where your resume has been uploaded "
                        "(optional - uses default if empty)"
                    ),
                )
                content_type = gr.Dropdown(
                    choices=["cover_letter", "bullets", "linkedin_note"],
                    value=None,
                    label="Content Type",
                    info="Select the type of content to generate",
                )
                form_error = gr.Markdown("", elem_classes=["form-error"])
                generate_btn = gr.Button(
                    "Generate Content",
                    variant="primary",
                    size="lg",
                    elem_classes=["btn-primary"],
                    interactive=False,
                )

    # Phase 2: Chat Interface
    with gr.Group(visible=False) as chat_phase:
        with gr.Row(elem_classes=["container", "section"]):
            with gr.Column(elem_classes=["chat-phase-container", "card"]):
                with gr.Row(elem_classes=["chat-header-row"]):
                    gr.Markdown(
                        "<div class='chat-page-header'><h1 class='page-title'>Job Application Writer</h1></div>",
                        elem_classes=["chat-title"],
                    )
                    new_session_btn = gr.Button(
                        "New chat",
                        variant="primary",
                        size="sm",
                        elem_classes=["plus-button"],
                        min_width=48,
                    )
                chatbot = gr.Chatbot(
                    label="Conversation",
                    height=500,
                    elem_classes=["chat-container"],
                    show_label=False,
                )

                with gr.Group(
                    visible=True, elem_classes=["section"]
                ) as feedback_section:
                    cancel_run_btn = gr.Button(
                        "Cancel Run",
                        variant="stop",
                        size="sm",
                        elem_classes=["btn-secondary"],
                        visible=False,  # Hidden by default, shown when run is active
                    )
                    cancel_status_msg = gr.Markdown("", visible=False)
                    feedback_input = gr.Textbox(
                        label="Your Feedback",
                        placeholder=(
                            "Provide feedback to improve the content, "
                            "or leave empty to approve..."
                        ),
                        lines=3,
                    )
                    with gr.Row():
                        send_btn = gr.Button(
                            "Send Feedback",
                            variant="primary",
                            elem_classes=["btn-primary"],
                            interactive=False,
                        )
                        approve_btn = gr.Button(
                            "Approve Final Version",
                            variant="secondary",
                            elem_classes=["btn-secondary"],
                            interactive=False,
                        )

                with gr.Group(
                    visible=False, elem_classes=["section"]
                ) as action_buttons:
                    with gr.Row():
                        copy_btn = gr.Button(
                            "Copy to Clipboard",
                            variant="secondary",
                            elem_classes=["btn-secondary"],
                        )
                        download_btn = gr.Button(
                            "Download",
                            variant="secondary",
                            elem_classes=["btn-secondary"],
                        )
                    copy_textbox = gr.Textbox(
                        label="Content (select and copy manually)",
                        visible=False,
                        interactive=True,
                        lines=10,
                    )

                download_file = gr.File(label="Download", visible=False)

    # Event Handlers
    def _validate_and_toggle(job_url_val, content_type_val, resume_url_val, email_val):
        is_valid, err_md = validate_form_inputs(
            job_url=job_url_val,
            content_type=content_type_val,
            resume_url=resume_url_val,
            email=email_val,
        )
        return gr.update(interactive=is_valid), err_md

    job_url.change(
        fn=_validate_and_toggle,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    content_type.change(
        fn=_validate_and_toggle,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    resume_url.change(
        fn=_validate_and_toggle,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    email.change(
        fn=_validate_and_toggle,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )

    generate_btn.click(
        fn=show_chat_interface,
        inputs=[chatbot, state, content_type],
        outputs=[chatbot, state, form_phase, chat_phase, send_btn, approve_btn],
    ).then(
        fn=execute_workflow,
        inputs=[job_url, content_type, resume_url, chatbot, state],
        outputs=[chatbot, state, send_btn, approve_btn, cancel_run_btn],
    )

    def handle_cancel_run(current_state):
        """Handle cancel run button click."""
        # Ensure we have a dict and not None
        if not current_state:
            current_state = {}

        result = cancel_current_run(current_state)
        status = result.get("status", "error")
        message = result.get("message", "")

        # Update state with result (preserve existing state keys, update with result)
        updated_state = current_state.copy()
        updated_state.update(result)

        # Hide button on success, show status message
        if status == "cancelled":
            return (
                updated_state,  # Updated state
                gr.update(visible=False),  # Hide cancel button
                gr.update(visible=True, value=f"✓ {message}"),  # Show success message
            )
        else:
            # Show error message but keep button visible
            return (
                current_state,  # Keep current state on error
                gr.update(visible=True),  # Keep button visible
                gr.update(visible=True, value=f"⚠ {message}"),  # Show error message
            )

    cancel_run_btn.click(
        fn=handle_cancel_run,
        inputs=[state],
        outputs=[state, cancel_run_btn, cancel_status_msg],
    )

    send_btn.click(
        fn=handle_feedback,
        inputs=[chatbot, feedback_input, state],
        outputs=[chatbot, feedback_input, state, cancel_run_btn],
    )

    approve_btn.click(
        fn=approve_final_content,
        inputs=[chatbot, state],
        outputs=[chatbot, feedback_section, action_buttons],
    )

    copy_btn.click(
        fn=extract_message_content,
        inputs=[chatbot],
        outputs=[copy_textbox],
    ).then(
        lambda: gr.update(visible=True),
        outputs=[copy_textbox],
    )

    download_btn.click(
        fn=download_content_as_file,
        inputs=[chatbot, state],
        outputs=[download_file],
    )

    new_session_btn.click(
        fn=reset_session,
        inputs=None,
        outputs=[form_phase, chat_phase, chatbot, state],
    )

    demo.queue(max_size=10, default_concurrency_limit=2)


# Application Entry Point

if __name__ == "__main__":
    log_activity("Application started")
    demo.launch(server_name="0.0.0.0", server_port=APP_PORT, theme=gr.themes.Ocean())
