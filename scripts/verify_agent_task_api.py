#!/usr/bin/env python3
"""Isolated checks for the local agent task API; no server/model/media runtime."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
import agent_policy as policy  # noqa: E402
from agent_task_api import AgentTaskAPIError, AgentTaskService  # noqa: E402
from task_manager import TaskStore  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as tmp:
        store = TaskStore(Path(tmp) / "tasks.json")
        ledger = policy.AgentApprovalLedger(Path(tmp) / "approvals.json")
        gate = policy.AgentPolicyGate(ledger)
        service = AgentTaskService(store=store, policy_gate=gate)
        task = service.create_task({"agent_id": "image", "title": "Buat brief gambar"})
        assert task["status"] == "draft"
        assert task["provider_id"] == "strata"
        assert service.get_task(task["task_id"])["task"]["task_id"] == task["task_id"]
        assert len(service.get_task(task["task_id"])["events"]) == 1
        assert service.list_tasks()[0]["task_id"] == task["task_id"]
        ready = service.transition(task["task_id"], "ready")
        assert ready["status"] == "ready"
        try:
            service.transition(task["task_id"], "running")
        except AgentTaskAPIError:
            pass
        else:
            raise AssertionError("task API tidak boleh memulai eksekusi")
        try:
            service.create_task({"agent_id": "image", "title": "x", "provider_id": "remote"})
        except AgentTaskAPIError:
            pass
        else:
            raise AssertionError("field provider tidak boleh dikendalikan client")
        try:
            service.create_task({"agent_id": "unknown", "title": "x"})
        except AgentTaskAPIError:
            pass
        else:
            raise AssertionError("agent tidak dikenal harus ditolak")

        grants = {"image_edit", "image_adjust"}
        params = {"prompt": "buat latar biru", "width": 1024}
        draft_only = service.create_task({"agent_id": "image", "title": "Cek draft"})
        try:
            service.evaluate_policy(draft_only["task_id"], "image_edit", params,
                                    grants, grants, grants, "asset:photo-01")
        except Exception as exc:
            assert "status ready" in str(exc)
        else:
            raise AssertionError("task draft tidak boleh dievaluasi policy")

        second = service.create_task({"agent_id": "image", "title": "Edit gambar"})
        second = service.transition(second["task_id"], "ready")
        request = service.evaluate_policy(
            second["task_id"], "image_edit", params, grants, grants, grants,
            target_ref="asset:photo-01",
        )
        assert request["decision"] == "requires_approval"
        service.decide_approval(request["approval_id"], "approve")

        changed = service.evaluate_policy(
            second["task_id"], "image_edit", {"prompt": "latar merah", "width": 1024},
            grants, grants, grants, target_ref="asset:photo-01",
            approval_id=request["approval_id"],
        )
        assert changed["decision"] == "denied"

        allowed = service.evaluate_policy(
            second["task_id"], "image_edit", params, grants, grants, grants,
            target_ref="asset:photo-01", approval_id=request["approval_id"],
        )
        assert allowed["decision"] == "policy_allowed"

        replay = service.evaluate_policy(
            second["task_id"], "image_edit", params, grants, grants, grants,
            target_ref="asset:photo-01", approval_id=request["approval_id"],
        )
        assert replay["decision"] == "denied"

        third = service.create_task({"agent_id": "video", "title": "Analisis video"})
        linked = service.add_dependency(third["task_id"], task["task_id"])
        assert linked["depends_on"] == [task["task_id"]]
        try:
            service.add_dependency(task["task_id"], third["task_id"])
        except Exception:
            pass
        else:
            raise AssertionError("dependency cycle harus ditolak")

        profiles = {item["id"]: item for item in service.list_profiles()}
        assert set(profiles) == {"research", "script", "image", "video", "audio", "quality"}
        assert "image.adjust" in profiles["image"]["allowed_tools"]
        assert all("system_prompt_ref" not in item for item in profiles.values())
        approvals = service.list_approvals()
        assert approvals and all("nonce" not in record for record in approvals)
        assert approvals[0]["approval_id"] == request["approval_id"]
    print("SUMMARY: 19 checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
