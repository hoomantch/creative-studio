"""Persistent task lifecycle store for the supervised Multi-Agent foundation.

The store records plans and state only. It never calls an LLM, invokes tools,
starts media jobs, or retries work automatically.
"""
from __future__ import annotations

import copy
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from agent_registry import PROFILE_IDS

DEFAULT_TASKS_PATH = Path(__file__).resolve().parents[1] / "output" / "ui" / "tasks.json"
TASK_STATUSES = {
    "draft", "ready", "running", "waiting_approval", "blocked",
    "completed", "failed", "cancelled", "needs_revision",
    "needs_reconciliation",
}
ALLOWED_TRANSITIONS = {
    "draft": {"ready", "blocked", "cancelled"},
    "ready": {"running", "blocked", "cancelled"},
    "running": {"waiting_approval", "completed", "failed", "cancelled", "needs_reconciliation"},
    "waiting_approval": {"ready", "blocked", "cancelled"},
    "blocked": {"ready", "cancelled"},
    "failed": {"needs_revision", "cancelled"},
    "needs_revision": {"ready", "cancelled"},
    "needs_reconciliation": {"completed", "failed", "blocked", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}
EVENT_LIMIT = 10000
TASK_LIMIT = 5000
DETAIL_FIELDS = {"provider_id", "model_id", "output_ref", "approval_ref", "error_code", "reason"}


class TaskStoreError(ValueError):
    """Raised for invalid task state, graph, or persistence data."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _safe_ref(value, field):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 512 or "\x00" in value:
        raise TaskStoreError(f"{field} harus berupa referensi string 1-512 karakter")
    lowered = value.lower()
    if lowered.startswith("data:") or "base64," in lowered:
        raise TaskStoreError(f"{field} tidak boleh menyimpan payload media/base64")
    return value.strip()


class TaskStore:
    """Thread-safe, atomic JSON store. A single application process owns the file."""

    def __init__(self, path=None, agent_ids=PROFILE_IDS):
        self.path = Path(path) if path is not None else DEFAULT_TASKS_PATH
        self.agent_ids = set(agent_ids)
        self._lock = threading.RLock()
        self._state = self._load()

    def _load(self):
        if not self.path.exists():
            return {"schema_version": 1, "tasks": [], "events": []}
        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise TaskStoreError(f"gagal membaca task store: {exc}") from None
        if (not isinstance(state, dict) or state.get("schema_version") != 1
                or not isinstance(state.get("tasks"), list)
                or not isinstance(state.get("events"), list)):
            raise TaskStoreError("format task store tidak valid")
        if len(state["tasks"]) > TASK_LIMIT or len(state["events"]) > EVENT_LIMIT:
            raise TaskStoreError("task store melewati batas kapasitas")
        ids = []
        for task in state["tasks"]:
            if not isinstance(task, dict) or not isinstance(task.get("task_id"), str):
                raise TaskStoreError("task store memiliki record/ID yang tidak valid")
            ids.append(task["task_id"])
        if len(ids) != len(set(ids)):
            raise TaskStoreError("task store memiliki ID duplikat")
        for task in state["tasks"]:
            if task.get("status") not in TASK_STATUSES or task.get("agent_id") not in self.agent_ids:
                raise TaskStoreError("task store memiliki status atau agent yang tidak valid")
            if isinstance(task.get("revision"), bool) or not isinstance(task.get("revision"), int) or task["revision"] < 1:
                raise TaskStoreError("task revision tidak valid")
            if "state_version" not in task:
                task["state_version"] = task["revision"]
            if isinstance(task.get("state_version"), bool) or not isinstance(task.get("state_version"), int) or task["state_version"] < 1:
                raise TaskStoreError("task state_version tidak valid")
        self._validate_graph(state["tasks"])
        return state

    def _write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp-" + uuid.uuid4().hex[:8])
        try:
            with tmp.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump(self._state, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
        finally:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass

    @staticmethod
    def _validate_graph(tasks):
        by_id = {task["task_id"]: task for task in tasks}
        visiting = set()
        visited = set()

        def visit(task_id):
            if task_id in visiting:
                raise TaskStoreError("dependency cycle terdeteksi")
            if task_id in visited:
                return
            visiting.add(task_id)
            task = by_id[task_id]
            deps = task.get("depends_on", [])
            if (not isinstance(deps, list)
                    or any(not isinstance(dep, str) or not dep for dep in deps)
                    or len(deps) != len(set(deps))):
                raise TaskStoreError("depends_on tidak valid")
            for dep_id in deps:
                if dep_id not in by_id:
                    raise TaskStoreError(f"dependency tidak ditemukan: {dep_id}")
                visit(dep_id)
            visiting.remove(task_id)
            visited.add(task_id)

        for task_id in by_id:
            visit(task_id)

    def _event(self, task_id, event_type, actor, detail=None, old_status=None, new_status=None):
        safe_detail = _safe_ref(detail, "event.detail") if detail is not None else None
        self._state["events"].append({
            "event_id": uuid.uuid4().hex,
            "at": _now(),
            "task_id": task_id,
            "type": event_type,
            "actor": str(actor or "system")[:80],
            "from_status": old_status,
            "to_status": new_status,
            "detail": safe_detail,
        })
        self._state["events"] = self._state["events"][-EVENT_LIMIT:]

    def create_task(self, agent_id, title, workflow_id=None, parent_task_id=None,
                    depends_on=None, input_ref=None, provider_id=None, model_id=None):
        with self._lock:
            if not isinstance(agent_id, str) or agent_id not in self.agent_ids:
                raise TaskStoreError(f"agent tidak dikenal: {agent_id}")
            if not isinstance(title, str) or not title.strip() or len(title) > 240:
                raise TaskStoreError("title harus berupa teks 1-240 karakter")
            if len(self._state["tasks"]) >= TASK_LIMIT:
                raise TaskStoreError("task store penuh")
            if depends_on is None:
                deps = []
            elif isinstance(depends_on, (list, tuple)):
                deps = list(depends_on)
            else:
                raise TaskStoreError("depends_on harus berupa daftar ID task")
            if any(not isinstance(dep, str) or not dep for dep in deps):
                raise TaskStoreError("dependency ID tidak valid")
            if len(deps) != len(set(deps)):
                raise TaskStoreError("dependency duplikat")
            existing = {t["task_id"] for t in self._state["tasks"]}
            if any(dep not in existing for dep in deps):
                raise TaskStoreError("semua dependency harus sudah ada")
            if parent_task_id is not None and (not isinstance(parent_task_id, str) or parent_task_id not in existing):
                raise TaskStoreError("parent_task_id tidak ditemukan/tidak valid")
            now = _now()
            task_id = uuid.uuid4().hex
            parent = next((t for t in self._state["tasks"] if t["task_id"] == parent_task_id), None)
            workflow_value = workflow_id if workflow_id is not None else (parent or {}).get("workflow_id") or uuid.uuid4().hex
            workflow_value = _safe_ref(workflow_value, "workflow_id")
            task = {
                "task_id": task_id,
                "workflow_id": workflow_value,
                "parent_task_id": parent_task_id,
                "depends_on": deps,
                "agent_id": agent_id,
                "provider_id": _safe_ref(provider_id, "provider_id"),
                "model_id": _safe_ref(model_id, "model_id"),
                "title": title.strip(),
                "input_ref": _safe_ref(input_ref, "input_ref"),
                "output_ref": None,
                "approval_ref": None,
                "error_code": None,
                "status": "draft",
                "revision": 1,
                "state_version": 1,
                "attempt_count": 0,
                "max_retries": 0,
                "idempotency_key": uuid.uuid4().hex,
                "created_at": now,
                "updated_at": now,
            }
            candidate = self._state["tasks"] + [task]
            self._validate_graph(candidate)
            self._state["tasks"].append(task)
            self._event(task_id, "task.created", "lead", detail="draft", new_status="draft")
            self._write()
            return copy.deepcopy(task)

    def add_dependency(self, task_id, dependency_id, actor="lead"):
        with self._lock:
            task = self._find(task_id)
            if task["status"] != "draft":
                raise TaskStoreError("dependency hanya dapat diubah saat task draft")
            if (not isinstance(dependency_id, str) or task_id == dependency_id
                    or dependency_id not in {t["task_id"] for t in self._state["tasks"]}):
                raise TaskStoreError("dependency tidak valid")
            if dependency_id in task["depends_on"]:
                return copy.deepcopy(task)
            candidate = copy.deepcopy(self._state["tasks"])
            target = next(t for t in candidate if t["task_id"] == task_id)
            target["depends_on"].append(dependency_id)
            self._validate_graph(candidate)
            task["depends_on"].append(dependency_id)
            task["revision"] += 1
            task["state_version"] += 1
            task["updated_at"] = _now()
            self._event(task_id, "task.dependency_added", actor, detail=dependency_id)
            self._write()
            return copy.deepcopy(task)

    def transition(self, task_id, new_status, actor="lead", details=None,
                   approval_decision=None, reconciled=False):
        with self._lock:
            task = self._find(task_id)
            old_status = task["status"]
            if not isinstance(new_status, str) or new_status not in TASK_STATUSES or new_status not in ALLOWED_TRANSITIONS[old_status]:
                raise TaskStoreError(f"transisi tidak diizinkan: {old_status} -> {new_status}")
            if old_status == "ready" and new_status == "running":
                self._require_dependencies_completed(task)
            if old_status == "blocked" and new_status == "ready":
                self._require_dependencies_completed(task)
            if old_status == "needs_revision" and new_status == "ready":
                self._require_dependencies_completed(task)
            if old_status == "waiting_approval":
                expected = "approved" if new_status == "ready" else "denied"
                if approval_decision != expected:
                    raise TaskStoreError("keputusan approval eksplisit diperlukan")
            if old_status == "needs_reconciliation" and not reconciled:
                raise TaskStoreError("task uncertain hanya boleh dipindah setelah rekonsiliasi manual")
            updates = {} if details is None else details
            if not isinstance(updates, dict) or set(updates) - DETAIL_FIELDS:
                raise TaskStoreError("field detail task tidak diizinkan")
            normalized = {}
            for key, value in updates.items():
                normalized[key] = _safe_ref(value, key)
            task.update(normalized)
            if old_status == "ready" and new_status == "running":
                task["attempt_count"] += 1
            task["status"] = new_status
            task["state_version"] += 1
            task["updated_at"] = _now()
            self._event(task_id, "task.status_changed", actor,
                        detail=approval_decision if old_status == "waiting_approval" else None,
                        old_status=old_status, new_status=new_status)
            self._write()
            return copy.deepcopy(task)

    def recover_interrupted(self):
        """Mark in-flight tasks uncertain; never replay or restart them automatically."""
        changed = []
        with self._lock:
            for task in self._state["tasks"]:
                if task["status"] == "running":
                    old = task["status"]
                    task["status"] = "needs_reconciliation"
                    task["state_version"] += 1
                    task["updated_at"] = _now()
                    self._event(task["task_id"], "task.recovery_required", "recovery",
                                detail="execution_state_unknown", old_status=old,
                                new_status="needs_reconciliation")
                    changed.append(task["task_id"])
            if changed:
                self._write()
        return changed

    def _require_dependencies_completed(self, task):
        by_id = {t["task_id"]: t for t in self._state["tasks"]}
        pending = [dep for dep in task["depends_on"] if by_id[dep]["status"] != "completed"]
        if pending:
            raise TaskStoreError("dependency belum selesai: " + ", ".join(pending))

    def _find(self, task_id):
        for task in self._state["tasks"]:
            if task["task_id"] == task_id:
                return task
        raise TaskStoreError(f"task tidak ditemukan: {task_id}")

    def get_task(self, task_id):
        with self._lock:
            return copy.deepcopy(self._find(task_id))

    def list_tasks(self, workflow_id=None):
        with self._lock:
            items = self._state["tasks"]
            if workflow_id is not None:
                items = [t for t in items if t["workflow_id"] == workflow_id]
            return copy.deepcopy(items)

    def list_events(self, task_id=None):
        with self._lock:
            items = self._state["events"]
            if task_id is not None:
                items = [e for e in items if e["task_id"] == task_id]
            return copy.deepcopy(items)
