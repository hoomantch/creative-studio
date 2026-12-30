#!/usr/bin/env python3
"""Deterministic tests for the logical agent registry; no model/runtime required."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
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


def expect_error(fn, label):
    try:
        fn()
    except registry.AgentRegistryError:
        print(f"[PASS] {label}")
        return
    raise AssertionError(label)


def main():
    data = json.loads((ROOT / "core" / "agent_profiles.json").read_text(encoding="utf-8"))
    valid = registry.validate_registry(data, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS)
    assert [p["id"] for p in valid["profiles"]] == list(registry.PROFILE_IDS)
    print("[PASS] enam profile valid dan urut deterministik")

    image = registry.get_profile(valid, "image")
    assert image["max_concurrency"] == 1 and image["provider_policy"] == "local-only"
    assert set(image["allowed_tools"]) == {"image.edit", "image.adjust"}
    print("[PASS] profile image serial, local-only, tool terbatas")

    effective = registry.effective_intents(
        image, lead_intents={"image_edit", "image_adjust", "video_op"},
        user_intents={"image_edit", "image_adjust", "video_op"},
    )
    assert effective == ["image_adjust", "image_edit"]
    print("[PASS] izin efektif adalah irisan profile, Lead, dan user")

    valid_output = {
        "status": "complete", "summary": "Brief visual selesai.",
        "artifacts": [{"kind": "image_prompt", "content": "Ilustrasi editorial."}],
        "notes": [],
    }
    assert registry.validate_output(image, valid_output) == valid_output
    print("[PASS] output envelope tervalidasi")

    bad = copy.deepcopy(data)
    bad["profiles"][0]["provider_policy"] = "external-allowed-with-consent"
    expect_error(lambda: registry.validate_registry(bad, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS),
                 "provider eksternal ditolak sebelum consent gate tersedia")

    bad = copy.deepcopy(data)
    bad["profiles"][0]["allowed_tools"] = ["shell.exec"]
    expect_error(lambda: registry.validate_registry(bad, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS),
                 "tool yang tidak terdaftar ditolak")

    bad = copy.deepcopy(data)
    bad["profiles"][0]["system_prompt_ref"] = "prompts/agents/../../secrets.md"
    expect_error(lambda: registry.validate_registry(bad, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS),
                 "path prompt traversal ditolak")

    bad = copy.deepcopy(data)
    bad["profiles"][0]["max_concurrency"] = 6
    expect_error(lambda: registry.validate_registry(bad, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS),
                 "konkurensi lebih dari satu ditolak")

    bad = copy.deepcopy(data)
    bad["profiles"].pop()
    expect_error(lambda: registry.validate_registry(bad, known_intents=KNOWN_INTENTS, known_tools=KNOWN_TOOLS),
                 "jumlah spesialis wajib tepat enam")

    disabled = copy.deepcopy(valid)
    disabled["profiles"][0]["enabled"] = False
    expect_error(lambda: registry.get_profile(disabled, "research"),
                 "profile disabled tidak dapat dipilih")

    expect_error(lambda: registry.validate_output(image, {"status": "complete"}),
                 "output tanpa field wajib ditolak")
    print("SUMMARY: 11 checks passed (not executed in this change).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
