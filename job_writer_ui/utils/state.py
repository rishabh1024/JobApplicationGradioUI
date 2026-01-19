"""
State management helpers.

This module provides functions for managing application state,
including session resets and state initialization.
"""

from typing import Dict, List, Tuple

import gradio as gr


def reset_session() -> Tuple[Dict, Dict, List, Dict]:
    """
    Reset UI to form phase and clear state.

    Returns:
        Tuple of (form_visibility, chat_visibility, empty_chat_history, empty_state)
    """
    form_visibility = gr.update(visible=True)
    chat_visibility = gr.update(visible=False)
    empty_history: List = []
    empty_state: Dict = {}

    return form_visibility, chat_visibility, empty_history, empty_state
