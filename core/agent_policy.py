"""Deterministic policy evaluation and task-bound, single-use approvals.

This module authorizes proposals only. It does not dispatch tools or execute jobs.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import threading
import time
import uuid
from pathlib import Path

POLICY_VERSION = 1
DEFAULT_APPROVALS_PATH = Path(__file__).resolve().parents[1] / "output" / "ui" / "agent-approvals.json"
INTENT_RISK = {
    "system_status": "R0",
    "video_analyze": "R0",
    "image_adjust": "R2",
    "motion_scaffold": "R2",
    "image_edit": "R3",
    "video_clip": "R3",
    "video_extract": "R3",
    "video_scenes": "R3",
    "video_op": "R3",
}
RISK_ORDER = {f"R{i}": i for i in range(7)}
MAX_APPROVALS = 2000


class AgentPolicyError(ValueError):
    """Raised for malformed policy inputs or approval records."""


def _text(value, field, limit=512, optional=False):
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise AgentPolicyError(f"{field} tidak valid")
    lowered = value.lower()
    if lowered.startswith("data:") or "base64," in lowered:
        raise AgentPolicyError(f"{field} tidak boleh berisi payload media")
    return value.strip()


def params_fingerprint(params):
    if not isinstance(params, dict):
        raise AgentPolicyError("params harus berupa object")
    try:
        raw = json.dumps(params, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        raise AgentPolicyError("params bukan JSON deterministik") from None
    if len(raw) > 65536:
        raise AgentPolicyError("params melewati batas ukuran")
    return hashlib.sha256(raw).hexdigest()


def _validate_binding(binding):
    required = {"task_id", "task_revision", "profile_id", "intent", "params_hash",
                "target_ref", "risk_class", "policy_version"}
    if not isinstance(binding, dict) or set(binding) != required:
        raise AgentPolicyError("binding approval tidak valid")
    _text(binding["task_id"], "task_id", limit=80)
    _text(binding["profile_id"], "profile_id", limit=40)
    _text(binding["intent"], "intent", limit=80)
    if (isinstance(binding["task_revision"], bool)
            or not isinstance(binding["task_revision"], int) or binding["task_revision"] < 1):
        raise AgentPolicyError("task_revision tidak valid")
    digest = binding["params_hash"]
    if (not isinstance(digest, str) or len(digest) != 64
            or any(char not in "0123456789abcdef" for char in digest.lower())):
        raise AgentPolicyError("params_hash tidak valid")
    _text(binding["target_ref"], "target_ref", optional=True)
    if not isinstance(binding["risk_class"], str) or binding["risk_class"] not in RISK_ORDER:
        raise AgentPolicyError("risk_class tidak valid")
    if isinstance(binding["policy_version"], bool) or binding["policy_version"] != POLICY_VERSION:
        raise AgentPolicyError("policy_version tidak didukung")


def _binding(task_id, task_revision, profile_id, intent, params_hash, target_ref, risk_class):
    return {
        "task_id": task_id,
        "task_revision": task_revision,
        "profile_id": profile_id,
        "intent": intent,
        "params_hash": params_hash,
        "target_ref": target_ref,
        "risk_class": risk_class,
        "policy_version": POLICY_VERSION,
    }


class AgentApprovalLedger:
    """Atomic JSON ledger; approvals are bound to exact task/action and consumed once."""

    def __init__(self, path=None, ttl=300):
        self.path = Path(path) if path is not None else DEFAULT_APPROVALS_PATH
        self.ttl = max(30, min(int(ttl), 1800))
        self._lock = threading.RLock()
        self._records = self._load()

    def _load(self):
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentPolicyError(f"gagal membaca approval ledger: {exc}") from None
        if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("approvals"), list):
            raise AgentPolicyError("format approval ledger tidak valid")
        records = data["approvals"]
        if len(records) > MAX_APPROVALS:
            raise AgentPolicyError("approval ledger melewati batas kapasitas")
        ids = []
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("approval_id"), str):
                raise AgentPolicyError("record approval tidak valid")
            ids.append(record["approval_id"])
            if record.get("status") not in {"pending", "approved", "denied", "expired", "used"}:
                raise AgentPolicyError("status approval tidak valid")
            _validate_binding(record.get("binding"))
            if (not isinstance(record.get("nonce"), str) or len(record["nonce"]) != 32
                    or isinstance(record.get("created_at"), bool)
                    or not isinstance(record.get("created_at"), (int, float))
                    or not math.isfinite(record["created_at"])
                    or isinstance(record.get("expires_at"), bool)
                    or not isinstance(record.get("expires_at"), (int, float))
                    or not math.isfinite(record["expires_at"])):
                raise AgentPolicyError("metadata approval tidak valid")
        if len(ids) != len(set(ids)):
            raise AgentPolicyError("approval ID duplikat")
        return records

    def _write(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp-" + uuid.uuid4().hex[:8])
        try:
            with tmp.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump({"schema_version": 1, "approvals": self._records[-MAX_APPROVALS:]},
                          handle, ensure_ascii=False, indent=2)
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

    def request(self, binding, ttl=None):
        _validate_binding(binding)
        with self._lock:
            now = time.time()
            for record in reversed(self._records):
                if (record.get("binding") == binding and record.get("status") == "pending"
                        and record.get("expires_at", 0) > now):
                    return copy.deepcopy(record)
            if len(self._records) >= MAX_APPROVALS:
                self._records = self._records[-(MAX_APPROVALS - 1):]
            duration = self.ttl if ttl is None else max(30, min(int(ttl), 1800))
            record = {
                "approval_id": uuid.uuid4().hex[:12],
                "nonce": uuid.uuid4().hex,
                "binding": copy.deepcopy(binding),
                "status": "pending",
                "created_at": now,
                "expires_at": now + duration,
                "decided_at": None,
                "actor": None,
                "consumed_at": None,
            }
            self._records.append(record)
            self._write()
            return copy.deepcopy(record)

    def decide(self, approval_id, decision, actor="user", now=None):
        with self._lock:
            record = self._find(approval_id)
            current = time.time() if now is None else float(now)
            if not math.isfinite(current):
                raise AgentPolicyError("timestamp keputusan tidak valid")
            if record["status"] != "pending":
                raise AgentPolicyError("approval bukan pending atau sudah digunakan")
            if record["expires_at"] <= current:
                record["status"] = "expired"
                self._write()
                raise AgentPolicyError("approval sudah kedaluwarsa")
            if not isinstance(decision, str) or decision not in {"approve", "deny"}:
                raise AgentPolicyError("keputusan harus approve atau deny")
            record["status"] = "approved" if decision == "approve" else "denied"
            record["decided_at"] = current
            record["actor"] = _text(actor, "actor", limit=80)
            self._write()
            return copy.deepcopy(record)

    def consume(self, approval_id, expected_binding, now=None):
        with self._lock:
            record = self._find(approval_id)
            current = time.time() if now is None else float(now)
            if not math.isfinite(current):
                raise AgentPolicyError("timestamp konsumsi tidak valid")
            _validate_binding(expected_binding)
            if record["status"] != "approved":
                raise AgentPolicyError("approval belum disetujui atau sudah digunakan")
            if record["expires_at"] <= current:
                record["status"] = "expired"
                self._write()
                raise AgentPolicyError("approval sudah kedaluwarsa")
            if record.get("binding") != expected_binding or not record.get("nonce"):
                raise AgentPolicyError("approval tidak cocok dengan task/action saat ini")
            record["status"] = "used"
            record["consumed_at"] = current
            self._write()
            return copy.deepcopy(record)

    def _find(self, approval_id):
        for record in self._records:
            if record["approval_id"] == approval_id:
                return record
        raise AgentPolicyError("approval tidak ditemukan")

    def get(self, approval_id):
        with self._lock:
            return copy.deepcopy(self._find(approval_id))

    def list_records(self, limit=200):
        """Read-only view for the UI; the internal nonce never leaves the ledger."""
        try:
            limit = max(1, min(int(limit), MAX_APPROVALS))
        except (TypeError, ValueError):
            limit = 200
        with self._lock:
            records = self._records[-limit:]
            return [
                {key: copy.deepcopy(value) for key, value in record.items() if key != "nonce"}
                for record in reversed(records)
            ]


class AgentPolicyGate:
    """Compute least-privilege decisions; never execute a permitted proposal."""

    def __init__(self, ledger=None):
        self.ledger = ledger or AgentApprovalLedger()

    def evaluate(self, profile, intent, params, user_intents, lead_intents,
                 task_intents, task_id, task_revision, target_ref=None,
                 provider_id="strata", approval_id=None, now=None):
        if (not isinstance(profile, dict) or profile.get("enabled") is not True
                or not isinstance(profile.get("id"), str) or not profile.get("id")):
            return {"decision": "denied", "reason": "profile-disabled-or-invalid"}
        if profile.get("provider_policy") != "local-only" or provider_id != "strata":
            return {"decision": "denied", "reason": "provider-not-authorized"}
        if not isinstance(intent, str) or intent not in INTENT_RISK:
            return {"decision": "denied", "reason": "unknown-intent"}
        try:
            profile_grants = profile.get("allowed_intents", [])
            if not isinstance(profile_grants, list) or any(not isinstance(x, str) for x in profile_grants):
                raise TypeError
            if any(not isinstance(grants, (set, list, tuple)) or any(not isinstance(x, str) for x in grants)
                   for grants in (user_intents, lead_intents, task_intents)):
                raise TypeError
            grants = (
                set(profile_grants) & set(user_intents)
                & set(lead_intents) & set(task_intents)
            )
        except TypeError:
            return {"decision": "denied", "reason": "invalid-grant-set"}
        if intent not in grants:
            return {"decision": "denied", "reason": "intent-outside-effective-grants"}
        try:
            task_id = _text(task_id, "task_id", limit=80)
            if isinstance(task_revision, bool) or not isinstance(task_revision, int) or task_revision < 1:
                raise AgentPolicyError("task_revision tidak valid")
            target_ref = _text(target_ref, "target_ref", optional=True)
            digest = params_fingerprint(params)
        except AgentPolicyError as exc:
            return {"decision": "denied", "reason": str(exc)}

        action_risk = INTENT_RISK[intent]
        profile_risk = profile.get("risk_class", "R6")
        if not isinstance(profile_risk, str) or profile_risk not in RISK_ORDER:
            return {"decision": "denied", "reason": "invalid-profile-risk"}
        risk_class = max((action_risk, profile_risk), key=lambda value: RISK_ORDER[value])
        if RISK_ORDER[risk_class] >= 2 and not target_ref:
            return {"decision": "denied", "reason": "explicit-target-required", "risk_class": risk_class}
        binding = _binding(task_id, task_revision, profile.get("id"), intent,
                           digest, target_ref, risk_class)
        if RISK_ORDER[risk_class] < 2:
            return {"decision": "policy_allowed", "risk_class": risk_class,
                    "binding": binding, "approval_id": None}

        if not approval_id:
            record = self.ledger.request(binding)
            return {"decision": "requires_approval", "risk_class": risk_class,
                    "binding": binding, "approval_id": record["approval_id"],
                    "expires_at": record["expires_at"]}
        try:
            record = self.ledger.consume(approval_id, binding, now=now)
        except AgentPolicyError as exc:
            return {"decision": "denied", "reason": str(exc), "risk_class": risk_class}
        return {"decision": "policy_allowed", "risk_class": risk_class,
                "binding": binding, "approval_id": record["approval_id"]}
