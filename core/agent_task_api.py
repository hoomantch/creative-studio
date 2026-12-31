"""Local REST-facing service for supervised agent task records.

This service manages task metadata and policy decisions only. It never calls
Strata, dispatches tools, starts media jobs, or transitions tasks into execution.
"""
from __future__ import annotations

from agent_policy import AgentPolicyGate, INTENT_RISK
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
    """Thin application boundary over TaskStore and the supervised policy gate."""

    def __init__(self, store=None, registry=None, policy_gate=None):
        self.store = store or TaskStore()
        self.registry = registry or load_registry(
            known_intents=set(INTENT_RISK),
            known_tools=set(TOOL_REGISTRY),
        )
        self.policy_gate = policy_gate or AgentPolicyGate()

    def list_profiles(self):
        """Expose registry metadata for the Agent Inspector (read-only)."""
        fields = (
            "id", "name", "role", "description", "allowed_tools",
            "allowed_intents", "risk_class", "provider_policy",
            "timeout_seconds", "enabled",
        )
        return [
            {key: profile.get(key) for key in fields}
            for profile in self.registry.get("profiles", [])
        ]

    def list_approvals(self, limit=200):
        """List approval records without internal nonces (read-only)."""
        return self.policy_gate.ledger.list_records(limit=limit)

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

    def evaluate_policy(self, task_id, intent, params, user_intents,
                        lead_intents, task_intents, target_ref=None,
                        approval_id=None):
        """Evaluate a ready task proposal; never dispatch or change task state.

        Grant sets must come from trusted application layers, not request payloads.
        """
        task = self.store.get_task(task_id)
        if task.get("status") != "ready":
            raise AgentTaskAPIError("policy hanya dapat dievaluasi untuk task berstatus ready")
        try:
            profile = get_profile(self.registry, task.get("agent_id"))
        except Exception as exc:
            raise AgentTaskAPIError("profile agent task tidak tersedia") from exc
        if not isinstance(params, dict):
            raise AgentTaskAPIError("params harus berupa object")
        return self.policy_gate.evaluate(
            profile=profile,
            intent=intent,
            params=params,
            user_intents=user_intents,
            lead_intents=lead_intents,
            task_intents=task_intents,
            task_id=task["task_id"],
            task_revision=task["revision"],
            target_ref=target_ref,
            provider_id=task.get("provider_id", "strata"),
            approval_id=approval_id,
        )

    def decide_approval(self, approval_id, decision):
        """Record an explicit user decision in the same ledger used by this gate."""
        if not isinstance(approval_id, str) or not approval_id.strip():
            raise AgentTaskAPIError("approval_id tidak valid")
        if not isinstance(decision, str) or decision not in {"approve", "deny"}:
            raise AgentTaskAPIError("decision harus approve atau deny")
        try:
            return self.policy_gate.ledger.decide(
                approval_id, decision, actor="user"
            )
        except Exception as exc:
            raise AgentTaskAPIError(str(exc)) from exc
