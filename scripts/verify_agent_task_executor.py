#!/usr/bin/env python3
"""Supervised image task execution checks; all dispatch is mocked."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
import agent_policy as policy  # noqa: E402
from agent_task_api import AgentTaskService  # noqa: E402
from agent_task_executor import AgentTaskExecutor  # noqa: E402
from task_manager import TaskStore  # noqa: E402


def main():
    with tempfile.TemporaryDirectory(prefix="creative-studio-agent-exec-") as temp:
        store = TaskStore(Path(temp) / "tasks.json")
        gate = policy.AgentPolicyGate(
            policy.AgentApprovalLedger(Path(temp) / "approvals.json")
        )
        service = AgentTaskService(store=store, policy_gate=gate)
        executor = AgentTaskExecutor(
            service, user_intents={"image_adjust"}, lead_intents={"image_adjust"}
        )
        task = service.create_task({
            "agent_id": "image", "title": "Sesuaikan gambar",
            "input_ref": "output/test-image/source.png",
        })
        service.transition(task["task_id"], "ready")
        calls = []

        def validator(intent, params):
            assert intent == "image_adjust"
            assert params["source"] == task["input_ref"]
            if set(params) - {"source", "brightness"}:
                raise ValueError("field tidak diizinkan")
            value = max(-100, min(100, float(params.get("brightness", 0))))
            if value == 0:
                raise ValueError("Tidak ada perubahan")
            return {"source": params["source"], "brightness": value}

        def dispatch(handler, params):
            calls.append((handler, params))
            return {"output_ref": "output/ui/adjust-test.png"}

        proposal = executor.execute_image_adjust(
            task["task_id"], {"brightness": "20"}, validator, dispatch
        )
        assert proposal["decision"] == "requires_approval" and not calls, proposal
        assert service.get_task(task["task_id"])["task"]["status"] == "ready"
        print("[PASS] task menunggu approval dan belum dispatch")

        service.decide_approval(proposal["approval_id"], "approve")
        changed = executor.execute_image_adjust(
            task["task_id"], {"brightness": "21"}, validator, dispatch,
            approval_id=proposal["approval_id"],
        )
        assert changed["decision"] == "denied" and not calls
        print("[PASS] parameter berubah, approval tidak dapat dipakai")

        done = executor.execute_image_adjust(
            task["task_id"], {"brightness": "20"}, validator, dispatch,
            approval_id=proposal["approval_id"],
        )
        assert done["decision"] == "executed" and len(calls) == 1
        record = service.get_task(task["task_id"])["task"]
        assert record["status"] == "completed"
        assert record["output_ref"] == "output/ui/adjust-test.png"
        print("[PASS] approval valid menjalankan dispatch dan menyimpan output")

        try:
            executor.execute_image_adjust(
                task["task_id"], {"brightness": "20"}, validator, dispatch,
                approval_id=proposal["approval_id"],
            )
        except ValueError:
            pass
        else:
            raise AssertionError("task completed tidak boleh dieksekusi ulang")
        assert len(calls) == 1
        print("[PASS] approval sekali pakai dan task selesai tidak dapat dieksekusi ulang")

        other = service.create_task({
            "agent_id": "video", "title": "Task video",
            "input_ref": "output/test-image/source.png",
        })
        service.transition(other["task_id"], "ready")
        try:
            executor.execute_image_adjust(other["task_id"], {"brightness": "20"}, validator, dispatch)
        except ValueError:
            pass
        else:
            raise AssertionError("agent video tidak boleh memakai image.adjust")
        assert len(calls) == 1
        print("[PASS] agent yang salah ditolak")

    print("SUMMARY: 5 checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
