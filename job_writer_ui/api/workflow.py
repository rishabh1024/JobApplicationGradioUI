"""
LangGraph API integration module.

This module handles:
- Workflow initialization and execution
- Interrupt handling and state management
- Workflow resumption with user feedback
"""

from typing import Any, Dict, Optional, Tuple

from config import (
    ASSISTANT_ID,
    DEFAULT_RESUME_PATH,
    LANGGRAPH_CLIENT,
    logger,
    log_activity,
)


class WorkflowError(Exception):
    """Custom exception for workflow-related errors."""

    pass


def get_current_workflow_node(state_dict: Dict[str, Any]) -> str:
    """
    Extract current node from thread state.

    Args:
        state_dict: Thread state dictionary

    Returns:
        Current node name, defaults to 'human_approval' if not found
    """
    next_nodes = state_dict.get("next", [])
    current_node = next_nodes[0] if next_nodes else None

    if not current_node:
        current_node = "human_approval"
        logger.warning(
            "Could not extract current_node from state, using fallback: %s",
            current_node,
        )
    else:
        log_activity("Extracted current_node", current_node=current_node)

    return current_node


def start_generation(
    job_url: str,
    content_type: str,
    state: Dict[str, Any],
    resume_url: Optional[str] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Start the workflow and handle potential interrupt.

    Args:
        job_url: Job posting URL
        content_type: Type of content to generate
        state: Current application state
        resume_url: Optional resume file URL (uses default if not provided)

    Returns:
        Tuple of (result_dict, updated_state).
        Result dict contains either interrupt info or completed result.

    Raises:
        WorkflowError: If workflow execution fails
        ValueError: If required parameters are missing
    """
    if not job_url or not job_url.strip():
        return {"error": "Please provide a job posting URL."}, state

    try:
        thread = LANGGRAPH_CLIENT.threads.create()
        thread_id = thread["thread_id"]
        log_activity("Created thread", thread_id=thread_id)

        resume_path = (
            resume_url.strip()
            if resume_url and resume_url.strip()
            else DEFAULT_RESUME_PATH
        )

        payload = {
            "resume_path": resume_path,
            "job_description_source": job_url.strip(),
            "content_category": content_type,
            "current_node": "load",
            "messages": [],
            "company_research_data": {},
        }

        run = LANGGRAPH_CLIENT.runs.create(
            thread_id=thread_id, assistant_id=ASSISTANT_ID, input=payload
        )
        run_id = (
            run.get("run_id") if isinstance(run, dict) else getattr(run, "run_id", None)
        )
        log_activity("Created initial run", run_id=run_id, thread_id=thread_id)

        LANGGRAPH_CLIENT.runs.wait(thread_id=thread_id, assistant_id=ASSISTANT_ID)

        thread_state = LANGGRAPH_CLIENT.threads.get_state(thread_id=thread_id)
        state_dict = (
            thread_state if isinstance(thread_state, dict) else thread_state.__dict__
        )

        if state_dict.get("interrupts"):
            interrupt_value = state_dict["interrupts"][0].get("value", {})
            current_node = get_current_workflow_node(state_dict)

            return {
                "status": "interrupted",
                "thread_id": thread_id,
                "draft": interrupt_value.get("draft", ""),
                "message": interrupt_value.get("message", "Please review the draft"),
                "current_node": current_node,
            }, {"thread_id": thread_id, "run_id": run_id, "current_node": current_node}

        return {
            "status": "completed",
            "result": state_dict.get("values", {}).get("output_data", state_dict),
        }, {"thread_id": thread_id, "run_id": run_id}

    except (ValueError, ConnectionError, RuntimeError) as error:
        logger.error("Request failed: %s", error, exc_info=True)
        return {"error": "Request failed", "details": str(error)}, state


def cancel_run(*, thread_id: str, run_id: str, action: str = "cancel") -> bool:
    """Cancel a LangGraph run safely.

    Returns True if cancellation request was sent successfully.
    """
    try:
        LANGGRAPH_CLIENT.runs.cancel(
            thread_id=thread_id,
            run_id=run_id,
            action=action,
        )
        log_activity("Cancelled run", thread_id=thread_id, run_id=run_id, action=action)
        return True
    except Exception as exc:
        log_activity(
            "Failed to cancel run",
            thread_id=thread_id,
            run_id=run_id,
            action=action,
            error=str(exc),
        )
        logger.warning(
            "Failed to cancel run %s for thread %s: %s",
            run_id,
            thread_id,
            exc,
            exc_info=True,
        )
        return False


def cancel_current_run(state: Dict[str, Any]) -> Dict[str, Any]:
    """Cancel the current run from UI.

    Args:
        state: Current application state containing thread_id and run_id

    Returns:
        Status dictionary with cancellation result
    """
    if not state:
        log_activity("Cancel attempted with empty state")
        return {
            "status": "error",
            "message": "No active run to cancel. State is empty.",
        }

    thread_id = state.get("thread_id")
    run_id = state.get("run_id")

    log_activity(
        "Cancel run requested",
        thread_id=thread_id,
        run_id=run_id,
        state_keys=list(state.keys()) if state else [],
    )

    if not thread_id or not run_id:
        return {
            "status": "error",
            "message": f"No active run to cancel. Missing thread_id or run_id. (thread_id={thread_id}, run_id={run_id})",
        }

    success = cancel_run(thread_id=thread_id, run_id=run_id, action="ui_cancel")
    print("Cancellation Message:", success)

    if success:
        return {
            "status": "cancelled",
            "message": "Run has been cancelled successfully.",
            "thread_id": thread_id,
            "run_id": run_id,
        }
    else:
        return {
            "status": "error",
            "message": "Failed to cancel the run. Please try again.",
            "thread_id": thread_id,
            "run_id": run_id,
        }


def resume_with_feedback(
    feedback: str, state: Dict[str, Any]
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Resume workflow after interrupt with user feedback.

    Empty feedback string means approve as-is.

    Args:
        feedback: User feedback text (empty string means approve)
        state: Current application state with thread_id

    Returns:
        Tuple of (result_dict, updated_state).
        Result dict contains completed result or error.

    Raises:
        WorkflowError: If resume fails
        ValueError: If thread_id is missing from state
    """
    thread_id = state.get("thread_id")
    if not thread_id:
        return {"error": "No active workflow to resume"}, state

    current_node = state.get("current_node", "human_approval")
    if not current_node:
        current_node = "human_approval"
        logger.warning(
            "No current_node in state for thread %s, using fallback: %s",
            thread_id,
            current_node,
        )

    log_activity(
        "Resuming thread",
        thread_id=thread_id,
        current_node=current_node,
        feedback=feedback[:50] if feedback else "empty",
    )

    try:
        LANGGRAPH_CLIENT.threads.update_state(
            thread_id=thread_id,
            values={"feedback": feedback.strip()},
            as_node=current_node,
        )
        log_activity("State updated", thread_id=thread_id, current_node=current_node)

        run = LANGGRAPH_CLIENT.runs.create(
            thread_id=thread_id, assistant_id=ASSISTANT_ID, input=None
        )
        run_id = (
            run.get("run_id") if isinstance(run, dict) else getattr(run, "run_id", None)
        )
        log_activity("Created resume run", run_id=run_id, thread_id=thread_id)

        LANGGRAPH_CLIENT.runs.wait(thread_id=thread_id, assistant_id=ASSISTANT_ID)

        final_state = LANGGRAPH_CLIENT.threads.get_state(thread_id=thread_id)
        state_dict = (
            final_state if isinstance(final_state, dict) else final_state.__dict__
        )

        # Update state with the new run_id from resume
        updated_state = state.copy()
        updated_state["run_id"] = run_id

        return {
            "status": "completed",
            "result": state_dict.get("values", {}).get("output_data", state_dict),
        }, updated_state

    except (ValueError, ConnectionError, RuntimeError) as error:
        logger.error("Resume failed: %s", error, exc_info=True)
        return {"error": "Resume failed", "details": str(error)}, state
