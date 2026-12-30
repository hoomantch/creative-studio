"""Local REST-facing service for supervised agent task records.

This service manages task metadata only. It never calls Strata, dispatches tools,
starts media jobs, or transitions a task into an executing state.
"""
from __future__ import annotations

from agent_policy import INTENT_RISK
from agent_registry import get_profile, load_registry
from task_manager import TaskStore, TaskStoreError
from tool_gateway import TOOL_REGISTRY


class AgentTaskAPIError(ValueError):
    """Raised for invalid task API requests."""


CREATE_FIELDS = {
    "agent_id", "title", "workflow_id", "parent_task_id",
    "depends_on", "input_ref",
}
SAFE_TRANSITIONS = {"ready", "blocked", "cancelled"}


class AgentTaskService:
    """Thin application boundary over the persistent TaskStore."""

    def __init__(self, store=None, registry=None):
        self.store = store or TaskStore()
        self.registry = registry or load_registry(
            known_intents=set(INTENT_RISK),
            known_tools=set(TOOL_REGISTRY),
        )

    def list_tasks(self, workflow_id=None, limit=500):
        if workflow_id is not None:
            if not isinstance(workflow_id, str) or not workflow_id.strip() or len(workflow_id) > 512:
                raise AgentTaskAPIError("workflow_id tidak valid")
        items = self.store.list_tasks(workflow_id=workflow_id)
        items.sort(key=lambda item: item.get("updated_at", ""), reverse=True)
        return items[:max(1, min(int(limit), 500))]

    def get_task(self, task_id):
        task = self.store.get_task(task_id)
        return {"task": task, "events": self.store.list_events(task_id)}

    def create_task(self, payload):
        if not isinstance(payload, dict):
            raise AgentTaskAPIError("payload harus berupa object")
        unknown = set(payload) - CREATE_FIELDS
        if unknown:
            raise AgentTaskAPIError("field task tidak diizinkan: " + ", ".join(sorted(unknown)))
        agent_id = payload.get("agent_id")
        try:
            get_profile(self.registry, agent_id)
        except Exception as exc:
            raise AgentTaskAPIError("agent tidak tersedia atau dinonaktifkan") from exc
        # The initial integration is local-only and pins all task metadata to Strata.
        return self.store.create_task(
            agent_id=agent_id,
            title=payload.get("title"),
            workflow_id=payload.get("workflow_id"),
            parent_task_id=payload.get("parent_task_id"),
            depends_on=payload.get("depends_on"),
            input_ref=payload.get("input_ref"),
            provider_id="strata",
            model_id=None,
        )

    def transition(self, task_id, status):
        if not isinstance(status, str) or status not in SAFE_TRANSITIONS:
            raise AgentTaskAPIError(
                "transisi eksekusi hanya dapat dilakukan oleh scheduler terotorisasi"
            )
        return self.store.transition(task_id, status, actor="user")

    def add_dependency(self, task_id, dependency_id):
        return self.store.add_dependency(task_id, dependency_id, actor="user")
