"""Agent chat: OpenAI-compatible completions + optional echo to grandMA3 Chat.

Console send (official): ChatJoin \"MCP3\" then Chat \"text\"
https://help.malighting.com/grandMA3/2.4/HTML/keyword_chat.html

Inbound from the console message center is not documented over OSC — hole.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from ma3mcp.osc_client import send_cmd


SYSTEM = (
    "You are MCP3, a lighting-programmer assistant for grandMA3. "
    "Speak Italian unless the user writes another language. "
    "Prefer official command-line syntax (Store, Delete, Fixture n At …). "
    "Never invent universe counts, prices, or undocumented OSC. "
    "If a destructive command is needed, say so and wait — do not assume delete is allowed."
)


def complete(cfg: dict[str, Any], user_text: str) -> str:
    key = (cfg.get("openai_compatible_api_key") or cfg.get("openai_api_key") or "").strip()
    if not key:
        raise RuntimeError("nessuna chiave OpenAI / compatible in admin")
    base = str(cfg.get("openai_compatible_base_url") or "https://api.openai.com/v1").rstrip("/")
    model = str(cfg.get("openai_model") or "gpt-4o-mini")
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"LLM HTTP {e.code}") from e
    choices = data.get("choices") or []
    if not choices:
        raise RuntimeError("LLM empty")
    return str(choices[0].get("message", {}).get("content") or "").strip()


def echo_console(cfg: dict[str, Any], text: str) -> None:
    ip = str(cfg.get("target_ip") or "127.0.0.1")
    port = int(cfg.get("osc_port") or 8000)
    channel = str(cfg.get("chat_channel") or "MCP3")
    safe = text.replace('"', "'")[:400]
    send_cmd(ip, port, f'ChatJoin "{channel}"')
    send_cmd(ip, port, f'Chat "{safe}"')


def reply(cfg: dict[str, Any], user_text: str) -> dict[str, Any]:
    answer = complete(cfg, user_text)
    echoed = False
    if cfg.get("chat_echo_console"):
        echo_console(cfg, answer)
        echoed = True
    return {"reply": answer, "echo_console": echoed}
