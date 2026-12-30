#!/usr/bin/env python3
"""Deterministic task-store checks; no Strata, model, media, or UI runtime."""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from task_manager import TaskStore, TaskStoreError  # noqa: E402


def expect_error(fn, label):
    try:
        fn()
    except TaskStoreError:
        print(f"[PASS] {label}")
        return
    raise AssertionError(label)


def main():
    with tempfile.TemporaryDirectory(prefix="creative-studio-tasks-") as temp:
        path = Path(temp) / "tasks.json"
        store = TaskStore(path)
        first = store.create_task("research", "Susun research brief")
        second = store.create_task("script", "Susun naskah", parent_task_id=first["task_id"],
                                   depends_on=[first["task_id"]])
        store.transition(second["task_id"], "ready")
        expect_error(lambda: store.transition(second["task_id"], "running"),
                     "task dengan dependency pending tidak dapat dieksekusi")
        expect_error(lambda: store.add_dependency(first["task_id"], second["task_id"]),
                     "dependency cycle ditolak")

        store.transition(first["task_id"], "ready")
        store.transition(first["task_id"], "running")
        store.transition(first["task_id"], "completed")
        store.transition(second["task_id"], "running")
        store.transition(second["task_id"], "waiting_approval",
                         details={"approval_ref": "approval:demo"})
        expect_error(lambda: store.transition(second["task_id"], "ready"),
                     "approval tanpa keputusan eksplisit ditolak")
        store.transition(second["task_id"], "ready", approval_decision="approved")
        store.transition(second["task_id"], "running")
        store.transition(second["task_id"], "completed",
                         details={"output_ref": "artifact:storyboard-01"})
        final_second = store.get_task(second["task_id"])
        assert final_second["revision"] == second["revision"]
        assert final_second["state_version"] > second["state_version"]
        print("[PASS] state transition menaikkan state_version, bukan plan revision")

        reopened = TaskStore(path)
        assert reopened.get_task(second["task_id"])["status"] == "completed"
        assert len(reopened.list_events(second["task_id"])) >= 5
        print("[PASS] state dan event bertahan setelah store dibuka ulang")

        interrupted = reopened.create_task("video", "Buat edit plan")
        reopened.transition(interrupted["task_id"], "ready")
        reopened.transition(interrupted["task_id"], "running")
        recovered = TaskStore(path)
        marked = recovered.recover_interrupted()
        assert interrupted["task_id"] in marked
        assert recovered.get_task(interrupted["task_id"])["status"] == "needs_reconciliation"
        expect_error(lambda: recovered.transition(interrupted["task_id"], "ready"),
                     "task uncertain tidak boleh replay otomatis")
        expect_error(lambda: recovered.create_task("unknown-agent", "Task asing"),
                     "agent di luar registry ditolak")
        expect_error(lambda: recovered.create_task("audio", "Payload media", input_ref="data:image/png;base64,AAAA"),
                     "referensi base64 tidak disimpan")

    print("SUMMARY: 8 checks passed (not executed in this change).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
