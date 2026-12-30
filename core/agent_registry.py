"""Validated registry for supervised, serial logical agents.

This module only loads and validates profiles. It does not call providers,
dispatch tools, create jobs, or grant permissions by itself.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

DEFAULT_REGISTRY_PATH = Path(__file__).with_name("agent_profiles.json")
PROFILE_IDS = ("research", "script", "image", "video", "audio", "quality")
PROVIDER_POLICIES = {"local-only"}
RISK_CLASSES = {"R0", "R1", "R2", "R3", "R4", "R5", "R6"}
PROFILE_FIELDS = {
    "id", "name", "role", "description", "system_prompt_ref",
    "provider_policy", "allowed_tools", "allowed_intents",
    "input_schema", "output_schema", "risk_class", "timeout_seconds",
    "max_retries", "max_concurrency", "enabled",
}
_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")


class AgentRegistryError(ValueError):
    """Raised when the profile registry is malformed or exceeds policy."""


def _require_text(value, field, limit=240):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise AgentRegistryError(f"{field} harus berupa teks 1-{limit} karakter")


def _string_list(value, field):
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise AgentRegistryError(f"{field} harus berupa daftar string")
    if len(value) != len(set(value)):
        raise AgentRegistryError(f"{field} tidak boleh berisi duplikat")
    return set(value)


def _validate_schema(value, field):
    if not isinstance(value, dict) or value.get("type") != "object":
        raise AgentRegistryError(f"{field} harus berupa object schema")
    required = value.get("required", [])
    properties = value.get("properties", {})
    if not isinstance(required, list) or not isinstance(properties, dict):
        raise AgentRegistryError(f"{field} memiliki required/properties yang tidak valid")
    if any(not isinstance(k, str) or k not in properties for k in required):
        raise AgentRegistryError(f"{field}.required harus menunjuk properties yang tersedia")


def validate_registry(data, known_intents=(), known_tools=()):
    """Validate registry against capabilities actually registered by the host.

    Empty known_tools is intentional until a mediated Tool Gateway exists.
    Profiles cannot invent intents/tools or opt into external providers.
    """
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise AgentRegistryError("schema_version harus 1")
    profiles = data.get("profiles")
    if not isinstance(profiles, list):
        raise AgentRegistryError("profiles harus berupa daftar")

    intents = set(known_intents)
    tools = set(known_tools)
    found = {}
    for profile in profiles:
        if not isinstance(profile, dict):
            raise AgentRegistryError("setiap profile harus berupa object")
        unknown_fields = set(profile) - PROFILE_FIELDS
        missing_fields = PROFILE_FIELDS - set(profile)
        if unknown_fields:
            raise AgentRegistryError(f"field profile tidak dikenal: {sorted(unknown_fields)}")
        if missing_fields:
            raise AgentRegistryError(f"field profile hilang: {sorted(missing_fields)}")

        profile_id = profile.get("id")
        if not isinstance(profile_id, str) or not _ID_RE.fullmatch(profile_id):
            raise AgentRegistryError("id profile tidak valid")
        if profile_id in found:
            raise AgentRegistryError(f"profile duplikat: {profile_id}")

        for field in ("name", "role", "description", "system_prompt_ref"):
            _require_text(profile[field], f"{profile_id}.{field}")
        prompt_ref = profile["system_prompt_ref"].replace("\\", "/")
        if (not prompt_ref.startswith("prompts/agents/") or prompt_ref.startswith("/")
                or any(part in ("", ".", "..") for part in prompt_ref.split("/"))):
            raise AgentRegistryError(f"{profile_id}.system_prompt_ref di luar prompts/agents")

        if not isinstance(profile["provider_policy"], str) or profile["provider_policy"] not in PROVIDER_POLICIES:
            raise AgentRegistryError(f"{profile_id}: provider eksternal belum diizinkan")
        allowed_tools = _string_list(profile["allowed_tools"], f"{profile_id}.allowed_tools")
        allowed_intents = _string_list(profile["allowed_intents"], f"{profile_id}.allowed_intents")
        if not allowed_tools <= tools:
            raise AgentRegistryError(f"{profile_id}: tool tidak dikenal/tidak diizinkan")
        if not allowed_intents <= intents:
            raise AgentRegistryError(f"{profile_id}: intent tidak dikenal")
        _validate_schema(profile["input_schema"], f"{profile_id}.input_schema")
        _validate_schema(profile["output_schema"], f"{profile_id}.output_schema")

        if not isinstance(profile["risk_class"], str) or profile["risk_class"] not in RISK_CLASSES:
            raise AgentRegistryError(f"{profile_id}: risk_class tidak valid")
        timeout = profile["timeout_seconds"]
        retries = profile["max_retries"]
        concurrency = profile["max_concurrency"]
        if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 300:
            raise AgentRegistryError(f"{profile_id}: timeout_seconds harus 1-300")
        if isinstance(retries, bool) or not isinstance(retries, int) or not 0 <= retries <= 2:
            raise AgentRegistryError(f"{profile_id}: max_retries harus 0-2")
        if isinstance(concurrency, bool) or not isinstance(concurrency, int) or concurrency != 1:
            raise AgentRegistryError(f"{profile_id}: max_concurrency wajib 1 pada tahap awal")
        if not isinstance(profile["enabled"], bool):
            raise AgentRegistryError(f"{profile_id}: enabled harus boolean")
        found[profile_id] = profile

    if set(found) != set(PROFILE_IDS):
        missing = sorted(set(PROFILE_IDS) - set(found))
        extra = sorted(set(found) - set(PROFILE_IDS))
        raise AgentRegistryError(f"profil harus tepat enam spesialis; missing={missing}, extra={extra}")

    return {"schema_version": 1, "profiles": [copy.deepcopy(found[k]) for k in PROFILE_IDS]}


def load_registry(path=None, known_intents=(), known_tools=()):
    """Load JSON registry and return a validated, detached structure."""
    target = Path(path) if path is not None else DEFAULT_REGISTRY_PATH
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AgentRegistryError(f"gagal membaca registry: {exc}") from None
    validated = validate_registry(data, known_intents=known_intents, known_tools=known_tools)
    project_root = Path(__file__).resolve().parents[1]
    prompt_root = (project_root / "prompts" / "agents").resolve()
    for profile in validated["profiles"]:
        ref = profile["system_prompt_ref"]
        prompt_path = (project_root / Path(*ref.split("/"))).resolve()
        if not prompt_path.is_relative_to(prompt_root) or not prompt_path.is_file():
            raise AgentRegistryError(f"prompt tidak ditemukan/di luar root: {profile['id']}")
    return validated


def get_profile(registry, profile_id, enabled_only=True):
    """Return a detached profile; unknown/disabled profiles are rejected."""
    if profile_id not in PROFILE_IDS:
        raise AgentRegistryError(f"profile tidak dikenal: {profile_id}")
    for profile in registry.get("profiles", []):
        if profile.get("id") == profile_id:
            if enabled_only and not profile.get("enabled"):
                raise AgentRegistryError(f"profile dinonaktifkan: {profile_id}")
            return copy.deepcopy(profile)
    raise AgentRegistryError(f"profile tidak ditemukan: {profile_id}")


def effective_intents(profile, lead_intents, user_intents):
    """Compute least-privilege intersection; delegation can never add an intent."""
    return sorted(
        set(profile.get("allowed_intents", []))
        & set(lead_intents)
        & set(user_intents)
    )


def validate_output(profile, output):
    """Validate the common agent-result envelope before passing it downstream."""
    schema = profile.get("output_schema", {})
    if not isinstance(output, dict):
        raise AgentRegistryError("output agent harus berupa object")
    required = schema.get("required", [])
    missing = [key for key in required if key not in output]
    if missing:
        raise AgentRegistryError(f"output agent kehilangan field: {', '.join(missing)}")
    if output.get("status") not in {"complete", "needs_input", "blocked"}:
        raise AgentRegistryError("status output agent tidak valid")
    if not isinstance(output.get("summary"), str) or len(output["summary"]) > 4000:
        raise AgentRegistryError("summary output agent tidak valid")
    if not isinstance(output.get("artifacts"), list) or len(output["artifacts"]) > 50:
        raise AgentRegistryError("artifacts output agent tidak valid")
    if not isinstance(output.get("notes"), list) or len(output["notes"]) > 50 or any(
        not isinstance(item, str) or len(item) > 1000 for item in output["notes"]
    ):
        raise AgentRegistryError("notes output agent tidak valid")
    for artifact in output["artifacts"]:
        if not isinstance(artifact, dict) or set(artifact) - {"kind", "content", "ref"}:
            raise AgentRegistryError("artifact output agent memiliki bentuk tidak valid")
        if not isinstance(artifact.get("kind"), str) or not isinstance(artifact.get("content"), str):
            raise AgentRegistryError("artifact harus memiliki kind dan content berupa string")
        if len(artifact["content"]) > 20000:
            raise AgentRegistryError("artifact terlalu besar")
    return copy.deepcopy(output)
