"""Load/save MCP3 config. Secrets live in the user config dir, never in the repo."""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path
from typing import Any

import yaml

from ma3mcp.grammar import ACTIONS, DEFAULT_MATRIX, OBJECT_TYPES

APP_NAME = "ma3mcp"


def config_dir() -> Path:
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return root / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / APP_NAME
    return Path.home() / ".config" / APP_NAME


def config_path() -> Path:
    return config_dir() / "config.yaml"


def default_config() -> dict[str, Any]:
    return {
        "mcp_api_key": secrets.token_urlsafe(32),
        "openai_api_key": "",
        "openai_compatible_base_url": "https://api.openai.com/v1",
        "openai_compatible_api_key": "",
        "admin_bind": "127.0.0.1",
        "admin_port": 7733,
        "osc_port": 8000,
        "osc_tcp": False,
        "target_ip": "127.0.0.1",
        "scan_ports": [8000, 8001, 9000],
        "github_repo": "emrgim/MA3MCP",
        "auto_update": False,
        "chat_echo_console": True,
        "chat_channel": "MCP3",
        "openai_model": "gpt-4o-mini",
        "permissions": DEFAULT_MATRIX,
    }


def load_config() -> dict[str, Any]:
    path = config_path()
    data = default_config()
    if path.exists():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            data.update({k: v for k, v in loaded.items() if k != "permissions"})
            if isinstance(loaded.get("permissions"), dict):
                data["permissions"] = _merge_matrix(loaded["permissions"])
    else:
        save_config(data)
    return data


def save_config(data: dict[str, Any]) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    dumped = dict(data)
    dumped["permissions"] = _merge_matrix(dumped.get("permissions") or {})
    path.write_text(yaml.safe_dump(dumped, sort_keys=False, allow_unicode=True), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def _merge_matrix(raw: dict) -> dict[str, dict[str, bool]]:
    out = {obj: dict(flags) for obj, flags in DEFAULT_MATRIX.items()}
    for obj, flags in raw.items():
        if obj not in OBJECT_TYPES or not isinstance(flags, dict):
            continue
        for act, val in flags.items():
            if act in ACTIONS:
                out[obj][act] = bool(val)
    return out
