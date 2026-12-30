"""Single-task supervised execution boundary for the first image tool.

The host supplies validation and dispatch callbacks. This module never starts
models, subprocesses, or media jobs itself.
"""
from __future__ import annotations

from agent_registry import get_profile
from tool_gateway import TOOL_REGISTRY, ToolGateway


class AgentTaskExecutionError(ValueError):
    """Raised for invalid supervised execution requests."""


class AgentTaskExecutor:
    def __init__(self, task_service, user_intents=(), lead_intents=()):
        self.tasks = task_service
        self.user_intents = frozenset(user_intents)
        self.lead_intents = frozenset(lead_intents)
        self.gateway = ToolGateway(task_service.registry, task_service.policy_gate)

    def execute_image_adjust(self, task_id, params, validator, dispatch,
                              approval_id=None):
        """Execute image.adjust synchronously after task-bound user approval.

        The source is taken from the task's immutable input_ref, never from the
        request body. The host callbacks must be trusted application code.
        """
        if not isinstance(params, dict):
            raise AgentTaskExecutionError("params harus berupa object")
        task = self.tasks.store.get_task(task_id)
        if task.get("status") != "ready":
            raise AgentTaskExecutionError("task harus berstatus ready")
        if task.get("agent_id") != "image":
            raise AgentTaskExecutionError("tool image.adjust hanya untuk agent image")
        source_ref = task.get("input_ref")
        if not isinstance(source_ref, str) or not source_ref.strip():
            raise AgentTaskExecutionError("task harus memiliki input_ref gambar")
        if not callable(validator) or not callable(dispatch):
            raise AgentTaskExecutionError("validator dan dispatch host wajib tersedia")

        profile = get_profile(self.tasks.registry, task["agent_id"])
        tool = TOOL_REGISTRY["image.adjust"]

        def trusted_dispatch(handler, normalized):
            if handler != tool["handler"]:
                raise AgentTaskExecutionError("handler tool tidak cocok")
            self.tasks.store.transition(task_id, "running", actor="agent")
            try:
                result = dispatch(handler, normalized)
                if not isinstance(result, dict) or not isinstance(result.get("output_ref"), str):
                    raise AgentTaskExecutionError("dispatch tidak mengembalikan output_ref")
                self.tasks.store.transition(
                    task_id, "completed", actor="agent",
                    details={"output_ref": result["output_ref"]},
                )
                return result
            except Exception:
                self.tasks.store.transition(
                    task_id, "failed", actor="agent",
                    details={"error_code": "image_adjust_dispatch_failed"},
                )
                raise

        return self.gateway.execute(
            task=task,
            profile_id=profile["id"],
            intent=tool["intent"],
            params={**params, "source": source_ref},
            user_intents=self.user_intents,
            lead_intents=self.lead_intents,
            task_intents=set(profile.get("allowed_intents", [])),
            validator=validator,
            dispatch=trusted_dispatch,
            target_ref=source_ref,
            provider_id=task.get("provider_id") or "strata",
            approval_id=approval_id,
        )
