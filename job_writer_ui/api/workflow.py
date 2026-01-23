"""
LangGraph API integration module.

This module provides the WorkflowManager class, which encapsulates all
LangGraph interactions behind a clean service boundary. The manager handles:
- Workflow initialization and execution
- Interrupt handling and state management
- Workflow resumption with user feedback
- Run cancellation

All methods return plain data structures (no Gradio objects) for easy testing.
"""

from typing import TYPE_CHECKING, Any, Dict, Generator, Optional, Tuple

from config import LANGGRAPH_CLIENT
from constants import ASSISTANT_ID, DEFAULT_RESUME_PATH
from logging_config import get_logger, log_activity

if TYPE_CHECKING:
    from langgraph_sdk.client import SyncLangGraphClient

logger = get_logger(__name__)


class WorkflowError(Exception):
    """Custom exception for workflow-related errors."""

    pass


class WorkflowManager:
    """
    Manages all LangGraph workflow interactions.

    This class encapsulates thread creation, run execution, state management,
    and cancellation logic. It provides a clean interface for UI handlers
    to interact with the LangGraph backend.

    Attributes:
        client: LangGraph synchronous client instance
        assistant_id: ID of the LangGraph assistant to use
    """

    def __init__(self, client: "SyncLangGraphClient", assistant_id: str = ASSISTANT_ID):
        """
        Initialize the WorkflowManager.

        Args:
            client: LangGraph synchronous client instance
            assistant_id: ID of the LangGraph assistant (default from constants)
        """
        self.client = client
        self.assistant_id = assistant_id

    def _get_current_workflow_node(self, state_dict: Dict[str, Any]) -> str:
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
        self,
        job_url: str,
        content_type: str,
        state: Dict[str, Any],
        resume_url: Optional[str] = None,
    ) -> Generator[Tuple[Dict[str, Any], Dict[str, Any]], None, None]:
        """
        Start the workflow and stream progressive updates.

        Args:
            job_url: Job posting URL
            content_type: Type of content to generate
            state: Current application state
            resume_url: Optional resume file URL (uses default if not provided)

        Yields:
            Tuple of (result_dict, updated_state) for each stream event.
            Result dict contains status updates, draft content, or errors.

        Raises:
            WorkflowError: If workflow execution fails
            ValueError: If required parameters are missing
        """
        if not job_url or not job_url.strip():
            yield {"error": "Please provide a job posting URL."}, state
            return

        thread_id = None
        run_id = None

        try:
            thread = self.client.threads.create()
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

            # Stream the run execution
            for chunk in self.client.runs.stream(
                thread_id=thread_id,
                assistant_id=self.assistant_id,
                input=payload,
                stream_mode=["updates", "messages"],
            ):
                event = chunk.event
                data = chunk.data

                # Capture run_id from metadata event
                if event == "metadata" and run_id is None:
                    run_id = data.get("run_id")
                    if run_id:
                        log_activity(
                            "Captured run_id from stream",
                            run_id=run_id,
                            thread_id=thread_id,
                        )
                        # Yield initial state with run_id
                        # so cancel button becomes visible
                        yield {
                            "status": "streaming",
                            "message": "Workflow started...",
                        }, {"thread_id": thread_id, "run_id": run_id}

                # Yield message updates for real-time content
                elif event == "messages":
                    log_activity("Stream message event", thread_id=thread_id)
                    yield {
                        "status": "streaming",
                        "message": "Processing...",
                    }, {"thread_id": thread_id, "run_id": run_id}

                # Yield node updates
                elif event == "updates":
                    log_activity("Stream update event", thread_id=thread_id)
                    yield {
                        "status": "streaming",
                        "message": "Generating content...",
                    }, {"thread_id": thread_id, "run_id": run_id}

                # Handle end event - fetch final state
                elif event == "end":
                    log_activity("Stream ended", thread_id=thread_id)
                    break

            # Get final state after streaming completes
            thread_state = self.client.threads.get_state(thread_id=thread_id)
            state_dict = (
                thread_state
                if isinstance(thread_state, dict)
                else thread_state.__dict__
            )

            if state_dict.get("interrupts"):
                interrupt_value = state_dict["interrupts"][0].get("value", {})
                current_node = self._get_current_workflow_node(state_dict)

                yield {
                    "status": "interrupted",
                    "thread_id": thread_id,
                    "draft": interrupt_value.get("draft", ""),
                    "message": interrupt_value.get(
                        "message", "Please review the draft"
                    ),
                    "current_node": current_node,
                }, {
                    "thread_id": thread_id,
                    "run_id": run_id,
                    "current_node": current_node,
                }
            else:
                yield {
                    "status": "completed",
                    "result": state_dict.get("values", {}).get(
                        "output_data", state_dict
                    ),
                }, {"thread_id": thread_id, "run_id": run_id}

        except (ValueError, ConnectionError, RuntimeError) as error:
            logger.error("Request failed: %s", error, exc_info=True)
            yield {"error": "Request failed", "details": str(error)}, state

    def _cancel_run(
        self,
        *,
        thread_id: str,
        run_id: str,
        action="interrupt",
    ) -> bool:
        """
        Request cancellation of a LangGraph run.

        This method is best-effort:
        - Returns True if the cancellation request was accepted
        OR the run is already finished.
        - Returns False only for genuine failures (validation, auth, network).

        Args:
            thread_id: LangGraph thread ID
            run_id: LangGraph run ID
            action: Cancellation action ("interrupt" or "rollback")

        Returns:
            True if cancellation was accepted or unnecessary, False otherwise.
        """
        if not thread_id or not run_id:
            logger.warning(
                "Cancel run called with invalid identifiers: thread_id=%r run_id=%r",
                thread_id,
                run_id,
            )
            return False

        try:
            self.client.runs.cancel(
                thread_id=thread_id,
                run_id=run_id,
                action=action,
            )

            log_activity(
                "Cancel run requested",
                thread_id=thread_id,
                run_id=run_id,
                action=action,
            )
            return True

        except Exception as exc:
            # Treat "already finished / not found" as a soft success
            message = str(exc).lower()

            if "not found" in message or "already" in message:
                log_activity(
                    "Run already completed or not cancelable",
                    thread_id=thread_id,
                    run_id=run_id,
                    action=action,
                )
                logger.info(
                    "Run %s for thread %s was already finished or not cancelable",
                    run_id,
                    thread_id,
                )
                return True

            log_activity(
                "Cancel run failed",
                thread_id=thread_id,
                run_id=run_id,
                action=action,
                error=str(exc),
            )
            logger.warning(
                "Failed to cancel run %s for thread %s",
                run_id,
                thread_id,
                exc_info=True,
            )
            return False

    def cancel_current_run(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Cancel the current run from UI.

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
                "message": (
                    f"No active run to cancel. Missing thread_id or run_id. "
                    f"(thread_id={thread_id}, run_id={run_id})"
                ),
            }

        success = self._cancel_run(
            thread_id=thread_id, run_id=run_id
        )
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
        self, feedback: str, state: Dict[str, Any]
    ) -> Generator[Tuple[Dict[str, Any], Dict[str, Any]], None, None]:
        """
        Resume workflow after interrupt with user feedback, streaming updates.

        Empty feedback string means approve as-is.

        Args:
            feedback: User feedback text (empty string means approve)
            state: Current application state with thread_id

        Yields:
            Tuple of (result_dict, updated_state) for each stream event.
            Result dict contains status updates or completion result.

        Raises:
            WorkflowError: If resume fails
            ValueError: If thread_id is missing from state
        """
        thread_id = state.get("thread_id")
        if not thread_id:
            yield {"error": "No active workflow to resume"}, state
            return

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

        run_id = None

        try:
            self.client.threads.update_state(
                thread_id=thread_id,
                values={"feedback": feedback.strip()},
                as_node=current_node,
            )
            log_activity(
                "State updated", thread_id=thread_id, current_node=current_node
            )

            # Stream the resume run execution
            for chunk in self.client.runs.stream(
                thread_id=thread_id,
                assistant_id=self.assistant_id,
                input=None,
                stream_mode=["updates", "messages"],
            ):
                event = chunk.event
                data = chunk.data

                # Capture run_id from metadata event
                if event == "metadata" and run_id is None:
                    run_id = data.get("run_id")
                    if run_id:
                        log_activity(
                            "Captured run_id from resume stream",
                            run_id=run_id,
                            thread_id=thread_id,
                        )
                        updated_state = state.copy()
                        updated_state["run_id"] = run_id
                        yield {
                            "status": "streaming",
                            "message": "Processing feedback...",
                        }, updated_state

                # Yield message updates
                elif event == "messages":
                    log_activity("Resume stream message event", thread_id=thread_id)
                    updated_state = state.copy()
                    if run_id:
                        updated_state["run_id"] = run_id
                    yield {
                        "status": "streaming",
                        "message": "Generating updated content...",
                    }, updated_state

                # Yield node updates
                elif event == "updates":
                    log_activity("Resume stream update event", thread_id=thread_id)
                    updated_state = state.copy()
                    if run_id:
                        updated_state["run_id"] = run_id
                    yield {
                        "status": "streaming",
                        "message": "Finalizing...",
                    }, updated_state

                # Handle end event
                elif event == "end":
                    log_activity("Resume stream ended", thread_id=thread_id)
                    break

            # Get final state after streaming completes
            final_state = self.client.threads.get_state(thread_id=thread_id)
            state_dict = (
                final_state if isinstance(final_state, dict) else final_state.__dict__
            )

            # Update state with the new run_id from resume
            updated_state = state.copy()
            if run_id:
                updated_state["run_id"] = run_id

            yield {
                "status": "completed",
                "result": state_dict.get("values", {}).get("output_data", state_dict),
            }, updated_state

        except (ValueError, ConnectionError, RuntimeError) as error:
            logger.error("Resume failed: %s", error, exc_info=True)
            yield {"error": "Resume failed", "details": str(error)}, state


# Global workflow manager instance for backward compatibility
_workflow_manager = WorkflowManager(LANGGRAPH_CLIENT, ASSISTANT_ID)


# Backward compatibility functions - delegate to global manager instance
def start_generation(
    job_url: str,
    content_type: str,
    state: Dict[str, Any],
    resume_url: Optional[str] = None,
) -> Generator[Tuple[Dict[str, Any], Dict[str, Any]], None, None]:
    """
    DEPRECATED: Use WorkflowManager.start_generation() instead.

    Start the workflow and stream progressive updates.
    """
    yield from _workflow_manager.start_generation(
        job_url, content_type, state, resume_url
    )


def cancel_current_run(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    DEPRECATED: Use WorkflowManager.cancel_current_run() instead.

    Cancel the current run from UI.
    """
    return _workflow_manager.cancel_current_run(state)


def resume_with_feedback(
    feedback: str, state: Dict[str, Any]
) -> Generator[Tuple[Dict[str, Any], Dict[str, Any]], None, None]:
    """
    DEPRECATED: Use WorkflowManager.resume_with_feedback() instead.

    Resume workflow after interrupt with user feedback, streaming updates.
    """
    yield from _workflow_manager.resume_with_feedback(feedback, state)
