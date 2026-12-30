#!/usr/bin/env python3
"""Tool gateway tests with fake validator/dispatch; no runtime or media jobs."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
import agent_policy as policy  # noqa: E402
import agent_registry as registry  # noqa: E402
from tool_gateway import ToolGateway  # noqa: E402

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
    with tempfile.TemporaryDirectory(prefix="creative-studio-gateway-") as temp:
        ledger = policy.AgentApprovalLedger(Path(temp) / "approvals.json")
        gateway = ToolGateway(profiles, policy.AgentPolicyGate(ledger))
        image = registry.get_profile(profiles, "image")
        task = {"task_id": "task-image-01", "revision": 2}
        grants = {"image_edit", "image_adjust"}
        calls = []

        def validator(intent, params):
            if intent != "image_edit" or set(params) != {"prompt", "width"}:
                raise ValueError("invalid proposal")
            return {"prompt": str(params["prompt"]).strip(), "width": int(params["width"])}

        def dispatch(handler, params):
            calls.append((handler, params))
            return {"job_id": "mock-job-01"}

        first = gateway.execute(
            task, "image", "image_edit", {"prompt": "ganti latar", "width": "1024"},
            grants, grants, grants, validator, dispatch, target_ref="asset:photo-01",
        )
        assert first["decision"] == "requires_approval" and not calls
        print("[PASS] proposal R3 tidak dispatch sebelum approval")

        ledger.decide(first["approval_id"], "approve")
        changed = gateway.execute(
            task, "image", "image_edit", {"prompt": "ganti warna", "width": "1024"},
            grants, grants, grants, validator, dispatch, target_ref="asset:photo-01",
            approval_id=first["approval_id"],
        )
        assert changed["decision"] == "denied" and not calls
        print("[PASS] parameter berubah -> approval tidak berlaku")

        done = gateway.execute(
            task, "image", "image_edit", {"prompt": "ganti latar", "width": "1024"},
            grants, grants, grants, validator, dispatch, target_ref="asset:photo-01",
            approval_id=first["approval_id"],
        )
        assert done["decision"] == "executed" and len(calls) == 1
        assert calls[0][0] == "edit_image" and calls[0][1]["width"] == 1024
        print("[PASS] dispatch hanya setelah policy gate + approval valid")

        replay = gateway.execute(
            task, "image", "image_edit", {"prompt": "ganti latar", "width": "1024"},
            grants, grants, grants, validator, dispatch, target_ref="asset:photo-01",
            approval_id=first["approval_id"],
        )
        assert replay["decision"] == "denied" and len(calls) == 1
        print("[PASS] approval replay tidak menjalankan handler dua kali")

        no_permission = gateway.execute(
            task, "video", "video_op", {"action": "concat"},
            grants, grants, grants, validator, dispatch,
        )
        assert no_permission["decision"] == "denied" and len(calls) == 1
        print("[PASS] profile image tidak dapat memakai tool video")

        invalid = gateway.execute(
            task, "image", "image_edit", {"prompt": "x", "width": "invalid"},
            grants, grants, grants, validator, dispatch,
        )
        assert invalid["decision"] == "denied" and len(calls) == 1
        print("[PASS] validator host gagal -> tidak ada dispatch")

    print("SUMMARY: 6 checks (not executed in this change).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
