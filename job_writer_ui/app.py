"""
Main application entry point for Job Application Writer UI.

This module initializes the Gradio interface, creates UI components,
and wires event handlers. All business logic is delegated to specialized
modules (api, ui, utils).
"""

import os

# Third-party imports
import gradio as gr

# Local application imports
from constants import CHATBOT_HEIGHT
from logging_config import log_activity
from settings import settings
from ui.callbacks import (handle_cancel_run_click, reset_review_sections,
                          show_copy_textbox, validate_and_toggle_button)
from ui.handlers import (approve_final_content, execute_workflow,
                         handle_feedback, show_chat_interface)
from utils.content import extract_message_content
from utils.state import reset_session

# ============================================================================
# Gradio UI Definition
# ============================================================================

# Get the absolute path to the CSS file
_css_path = os.path.join(os.path.dirname(__file__), "static", "custom.css")

with gr.Blocks(title="Job Application Assistant") as demo:
    state = gr.State(value={})

    # ========================================================================
    # Phase 1: Form Interface
    # ========================================================================
    with gr.Group(visible=True) as form_phase:
        with gr.Row(
            variant="panel",
            elem_classes=["container", "section"]):
            gr.Markdown(
                    """
                    <div class="page-header">
                      <h1 class="page-title">Job Application Writer</h1>
                      <p class="helper-text">
                        Generate personalized job application content
                        from a job posting URL.
                      </p>
                    </div>
                    """
                )
        with gr.Row(
            variant="panel",
            elem_classes=["container", "section"]):
                with gr.Column(scale=1, elem_classes=["form-container", "card"]):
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

    # ========================================================================
    # Phase 2: Chat Interface
    # ========================================================================
    with gr.Group(visible=False) as chat_phase:
        with gr.Row(
            variant="panel",
            elem_classes=["container", "section"]):
            gr.Markdown(
                    (
                        "<div class='chat-page-header'>"
                        "<h1 class='page-title'>Job Application Writer</h1>"
                        "</div>"
                    ),
                    elem_classes=["chat-title"],
                    padding=True,

            )
        with gr.Row(elem_classes=["container", "section"]):
            with gr.Column(elem_classes=["chat-phase-container", "card"]):
                with gr.Row(elem_classes=["chat-header-row"]):
                    cancel_run_btn = gr.Button(
                        "⏹",
                        variant="stop",
                        size="sm",
                        elem_classes=["stop-button"],
                        min_width=40,
                        visible=False,
                    )
                    new_session_btn = gr.Button(
                        "+",
                        variant="primary",
                        size="sm",
                        elem_classes=["plus-button"],
                        min_width=40,
                    )
                chatbot = gr.Chatbot(
                    value=[{"role": "assistant", "content": "Just a moment while I generate your content..."}],
                    label="Conversation",
                    height=CHATBOT_HEIGHT,
                    elem_classes=["chat-container"],
                    show_label=False,
                    allow_file_downloads=False,
                    line_breaks=False,
                    buttons=['copy'],
                )

                with gr.Group(
                    visible=True, elem_classes=["section", "feedback-section"]
                ) as feedback_section:
                    with gr.Row(elem_classes=["feedback-row"], scale=1):
                        upload_btn = gr.UploadButton(
                            "📎",
                            file_types=[".pdf", ".docx", ".txt"],
                            file_count="single",
                            elem_classes=["upload-button"],
                            min_width=40,
                            variant="primary",
                            size="lg"
                        )
                        feedback_input = gr.Textbox(
                            placeholder="Type your feedback or leave empty to approve...",
                            lines=1,
                            show_label=False,
                            elem_classes=["feedback-input"],
                            scale=4,
                        )
                        send_btn = gr.Button(
                            "➤",
                            variant="primary",
                            elem_classes=["send-button"],
                            interactive=False,
                            min_width=40,
                        )
                    with gr.Row():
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
                    copy_textbox = gr.Textbox(
                        label="Content (select and copy manually)",
                        visible=False,
                        interactive=True,
                        lines=10,
                    )

    # ========================================================================
    # Event Handlers
    # ========================================================================

    # Form validation handlers
    job_url.change(
        fn=validate_and_toggle_button,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    content_type.change(
        fn=validate_and_toggle_button,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    resume_url.change(
        fn=validate_and_toggle_button,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )
    email.change(
        fn=validate_and_toggle_button,
        inputs=[job_url, content_type, resume_url, email],
        outputs=[generate_btn, form_error],
    )

    # Workflow generation handlers
    generate_btn.click(
        fn=show_chat_interface,
        inputs=[chatbot, state, content_type],
        outputs=[chatbot, state, form_phase, chat_phase, send_btn, approve_btn],
    ).then(
        fn=execute_workflow,
        inputs=[job_url, content_type, resume_url, chatbot, state],
        outputs=[chatbot, state, send_btn, approve_btn, cancel_run_btn],
    )

    # Cancellation handler
    cancel_run_btn.click(
        fn=handle_cancel_run_click,
        inputs=[chatbot, state],
        outputs=[chatbot, state, cancel_run_btn],
    )

    # Feedback and approval handlers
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

    # Content action handlers
    copy_btn.click(
        fn=extract_message_content,
        inputs=[chatbot],
        outputs=[copy_textbox],
    ).then(
        fn=show_copy_textbox,
        outputs=[copy_textbox],
    )

    # Session reset handler
    new_session_btn.click(
        fn=reset_session,
        inputs=None,
        outputs=[form_phase, chat_phase, chatbot, state],
    ).then(
        fn=reset_review_sections,
        outputs=[feedback_section, action_buttons],
    )

    demo.queue(max_size=10, default_concurrency_limit=2)


# ============================================================================
# Application Entry Point
# ============================================================================

if __name__ == "__main__":
    log_activity("Application started")
    demo.launch(
        server_name="0.0.0.0",
        server_port=settings.app_port,
        theme=gr.themes.Glass(),
        css_paths=[_css_path],
        share=True,
    )
