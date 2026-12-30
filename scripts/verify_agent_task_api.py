#!/usr/bin/env python3
"""Isolated checks for the local agent task API; no server/model/media runtime."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from agent_task_api import AgentTaskAPIError, AgentTaskService  # noqa: E402
from task_manager import TaskStore  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as tmp:
        store = TaskStore(Path(tmp) / "tasks.json")
        service = AgentTaskService(store=store)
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
        second = service.create_task({"agent_id": "video", "title": "Analisis video"})
        linked = service.add_dependency(second["task_id"], task["task_id"])
        assert linked["depends_on"] == [task["task_id"]]
        try:
            service.add_dependency(task["task_id"], second["task_id"])
        except Exception:
            pass
        else:
            raise AssertionError("dependency cycle harus ditolak")
    print("SUMMARY: 11 checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
