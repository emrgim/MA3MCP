"""Check/install updates from GitHub Releases (public repo, no token required)."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from typing import Any

from ma3mcp import __version__

DEFAULT_REPO = "emrgim/MA3MCP"


def latest_release(repo: str = DEFAULT_REPO) -> dict[str, Any]:
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "ma3mcp"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    tag = str(data.get("tag_name") or "").lstrip("v")
    return {
        "tag": tag,
        "html_url": data.get("html_url") or f"https://github.com/{repo}/releases",
        "body": data.get("body") or "",
        "current": __version__,
        "update_available": _newer(tag, __version__),
        "repo": repo,
    }


def apply_update(repo: str = DEFAULT_REPO, tag: str | None = None) -> dict[str, Any]:
    if tag:
        ref = tag if str(tag).startswith("v") else f"v{tag}"
        spec = f"git+https://github.com/{repo}.git@{ref}"
    else:
        spec = f"git+https://github.com/{repo}.git"
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", spec]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return {
        "ok": proc.returncode == 0,
        "spec": spec,
        "stdout": (proc.stdout or "")[-2000:],
        "stderr": (proc.stderr or "")[-2000:],
    }


def _newer(remote: str, local: str) -> bool:
    def parts(v: str) -> tuple[int, ...]:
        nums = []
        for p in v.replace("v", "").split("."):
            try:
                nums.append(int(p))
            except ValueError:
                nums.append(0)
        return tuple(nums or [0])

    if not remote:
        return False
    return parts(remote) > parts(local)
