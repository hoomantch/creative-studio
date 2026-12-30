#!/usr/bin/env python3
"""Deterministic policy/approval checks; no model, provider, or tool dispatch."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
import agent_policy as policy  # noqa: E402
import agent_registry as registry  # noqa: E402

KNOWN_INTENTS = {
    "image_edit", "image_adjust", "video_analyze", "video_clip",
    "video_extract", "video_scenes", "video_op", "motion_scaffold",
    "system_status",
}

KNOWN_TOOLS = {
    "image.edit", "image.adjust", "video.analyze", "video.clip",
    "video.extract", "video.scenes", "video.operation",
}


def main():
    raw = json.loads((ROOT / "core" / "agent_profiles.json").read_text(encoding="utf-8"))
    profiles = registry.validate_registry(raw, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS)
    image = registry.get_profile(profiles, "image")
    video = registry.get_profile(profiles, "video")

    with tempfile.TemporaryDirectory(prefix="creative-studio-policy-") as temp:
        ledger = policy.AgentApprovalLedger(Path(temp) / "approvals.json")
        gate = policy.AgentPolicyGate(ledger)
        grants = {"image_edit", "image_adjust", "video_analyze"}

        request = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar biru", "width": 1024},
            grants, grants, grants, "task-01", 3, target_ref="asset:photo-01",
        )
        assert request["decision"] == "requires_approval"
        record = ledger.get(request["approval_id"])
        assert "params" not in record and record["binding"]["params_hash"]
        missing_target = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar biru"},
            grants, grants, grants, "task-no-target", 1,
        )
        assert missing_target["decision"] == "denied"
        print("[PASS] aksi tulis/heavy wajib memiliki target eksplisit")

        print("[PASS] aksi R3 meminta approval dan ledger hanya menyimpan hash params")

        ledger.decide(request["approval_id"], "approve")
        changed = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar merah", "width": 1024},
            grants, grants, grants, "task-01", 3, target_ref="asset:photo-01",
            approval_id=request["approval_id"],
        )
        assert changed["decision"] == "denied"
        print("[PASS] approval ditolak bila parameter berubah")

        allowed = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar biru", "width": 1024},
            grants, grants, grants, "task-01", 3, target_ref="asset:photo-01",
            approval_id=request["approval_id"],
        )
        assert allowed["decision"] == "policy_allowed"
        replay = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar biru", "width": 1024},
            grants, grants, grants, "task-01", 3, target_ref="asset:photo-01",
            approval_id=request["approval_id"],
        )
        assert replay["decision"] == "denied"
        print("[PASS] approval cocok hanya sekali dan replay ditolak")

        changed_revision = gate.evaluate(
            image, "image_edit", {"prompt": "buat latar biru", "width": 1024},
            grants, grants, grants, "task-01", 4, target_ref="asset:photo-01",
            approval_id=request["approval_id"],
        )
        assert changed_revision["decision"] == "denied"
        print("[PASS] approval terikat ke task revision")

        denied = gate.evaluate(
            image, "video_op", {"action": "concat"}, grants, grants, grants,
            "task-02", 1,
        )
        assert denied["decision"] == "denied"
        print("[PASS] intent di luar izin profile ditolak")

        external = gate.evaluate(
            image, "image_edit", {"prompt": "x"}, grants, grants, grants,
            "task-03", 1, provider_id="cloud-free",
        )
        assert external["decision"] == "denied"
        print("[PASS] provider eksternal ditolak tanpa consent/provider policy")

        low_risk = gate.evaluate(
            video, "video_analyze", {"video": "asset:clip-01"},
            grants, grants, grants, "task-04", 1,
        )
        assert low_risk["decision"] == "policy_allowed" and low_risk["approval_id"] is None
        print("[PASS] aksi read-only yang diizinkan tidak meminta approval")

        bad_profile = copy.deepcopy(image)
        bad_profile["enabled"] = False
        disabled = gate.evaluate(
            bad_profile, "image_edit", {"prompt": "x"}, grants, grants, grants,
            "task-05", 1,
        )
        assert disabled["decision"] == "denied"
        print("[PASS] profile nonaktif ditolak")

        expired = ledger.request({
            "task_id": "task-exp", "task_revision": 1, "profile_id": "image",
            "intent": "image_edit", "params_hash": policy.params_fingerprint({}), "target_ref": None,
            "risk_class": "R3", "policy_version": policy.POLICY_VERSION,
        }, ttl=30)
        ledger.decide(expired["approval_id"], "approve", now=expired["created_at"] + 1)
        try:
            ledger.consume(expired["approval_id"], expired["binding"],
                           now=expired["expires_at"] + 1)
        except policy.AgentPolicyError:
            pass
        else:
            raise AssertionError("approval expired should be rejected")
        print("[PASS] approval kedaluwarsa ditolak")

    print("SUMMARY: 10 checks (not executed in this change).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
