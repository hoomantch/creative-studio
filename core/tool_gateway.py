"""Mediated tool gateway for agent proposals.

Only explicitly registered tools can be dispatched. The gateway revalidates
parameters and asks the policy gate before invoking a trusted host callback.
It never runs shell commands or media tools itself.
"""
from __future__ import annotations

from agent_registry import AgentRegistryError, get_profile, validate_registry
from agent_policy import AgentPolicyGate

TOOL_REGISTRY = {
    "image.edit": {"intent": "image_edit", "handler": "edit_image"},
    "image.adjust": {"intent": "image_adjust", "handler": "image_adjust"},
    "video.analyze": {"intent": "video_analyze", "handler": "video"},
    "video.clip": {"intent": "video_clip", "handler": "video"},
    "video.extract": {"intent": "video_extract", "handler": "video"},
    "video.scenes": {"intent": "video_scenes", "handler": "video"},
    "video.operation": {"intent": "video_op", "handler": "video"},
}


class ToolGatewayError(ValueError):
    """Raised when the host integration contract is invalid."""


class ToolGateway:
    def __init__(self, registry, policy_gate=None, tool_registry=None):
        if not isinstance(registry, dict) or not isinstance(registry.get("profiles"), list):
            raise ToolGatewayError("registry agent belum divalidasi")
        self.tools = dict(tool_registry or TOOL_REGISTRY)
        if any(not isinstance(spec, dict) or not isinstance(spec.get("intent"), str)
               or not isinstance(spec.get("handler"), str) for spec in self.tools.values()):
            raise ToolGatewayError("tool registry tidak valid")
        known_intents = {spec["intent"] for spec in self.tools.values()}
        self.registry = validate_registry(
            registry, known_intents=known_intents, known_tools=set(self.tools)
        )
        self.policy_gate = policy_gate or AgentPolicyGate()

    def execute(self, task, profile_id, intent, params, user_intents,
                lead_intents, task_intents, validator, dispatch,
                target_ref=None, provider_id="strata", approval_id=None):
        """Validate, authorize, then call a trusted dispatch callback.

        validator(intent, params) must return normalized params or raise.
        dispatch(handler_id, normalized_params) is supplied by the trusted host.
        """
        if not isinstance(task, dict):
            return {"decision": "denied", "reason": "invalid-task"}
        task_id = task.get("task_id")
        revision = task.get("revision")
        if (not isinstance(task_id, str) or not task_id
                or isinstance(revision, bool) or not isinstance(revision, int) or revision < 1):
            return {"decision": "denied", "reason": "invalid-task-revision"}
        if not callable(validator) or not callable(dispatch):
            raise ToolGatewayError("validator dan dispatch harus callback host tepercaya")
        tool = next((item for item in self.tools.items() if item[1].get("intent") == intent), None)
        if tool is None:
            return {"decision": "denied", "reason": "tool-not-registered"}
        tool_id, spec = tool
        try:
            profile = get_profile(self.registry, profile_id)
        except AgentRegistryError:
            return {"decision": "denied", "reason": "profile-not-available"}
        if tool_id not in profile.get("allowed_tools", []):
            return {"decision": "denied", "reason": "tool-outside-profile-grants"}
        try:
            normalized = validator(intent, params)
        except Exception:
            return {"decision": "denied", "reason": "parameter-validation-failed"}
        if not isinstance(normalized, dict):
            return {"decision": "denied", "reason": "invalid-normalized-params"}

        decision = self.policy_gate.evaluate(
            profile, intent, normalized, user_intents, lead_intents, task_intents,
            task_id, revision, target_ref=target_ref, provider_id=provider_id,
            approval_id=approval_id,
        )
        if decision.get("decision") != "policy_allowed":
            return {**decision, "tool_id": tool_id}
        try:
            result = dispatch(spec["handler"], normalized)
        except Exception:
            return {"decision": "dispatch_failed", "reason": "host-dispatch-error",
                    "tool_id": tool_id, "approval_consumed": bool(decision.get("approval_id"))}
        return {"decision": "executed", "tool_id": tool_id,
                "handler": spec["handler"], "result": result,
                "approval_consumed": bool(decision.get("approval_id"))}
