"""stdio MCP server for Hermes / Claude / Codex."""

from __future__ import annotations

import json
import sys
from typing import Any

from ma3mcp import __product__, __version__
from ma3mcp.chat import reply as chat_reply
from ma3mcp.config import load_config, save_config
from ma3mcp.grammar import catalog
from ma3mcp.osc_client import send_cmd
from ma3mcp.permissions import PermissionDenied, allowed
from ma3mcp.scan import scan as scan_hosts
from ma3mcp.updater import latest_release

TOOLS = [
    {
        "name": "ma3_health",
        "description": "MCP3 status: version, target IP, OSC port.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "ma3_scan",
        "description": "Probe OSC ports on target IP plus optional extra IPs.",
        "inputSchema": {
            "type": "object",
            "properties": {"ip": {"type": "string", "description": "Extra IPv4 to probe"}},
        },
    },
    {
        "name": "ma3_set_target",
        "description": "Set grandMA3 station IP and OSC port used for /cmd.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ip": {"type": "string"},
                "osc_port": {"type": "integer"},
            },
            "required": ["ip"],
        },
    },
    {
        "name": "ma3_permissions",
        "description": "Show the object×action permission matrix (delete defaults off).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "ma3_cmd",
        "description": "Send a grandMA3 command-line string via OSC /cmd. Gated by permissions.",
        "inputSchema": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
    {
        "name": "ma3_chat",
        "description": "Talk to the MCP3 agent (OpenAI-compatible key). Optionally echoes to console Chat.",
        "inputSchema": {
            "type": "object",
            "properties": {"message": {"type": "string"}},
            "required": ["message"],
        },
    },
    {
        "name": "ma3_keywords",
        "description": "Official grandMA3 2.4 command-line function/object catalog used for permission gating.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "ma3_update_check",
        "description": "Check GitHub Releases for a newer MCP3 version.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _result(req_id: Any, payload: Any) -> dict:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {"content": [{"type": "text", "text": text}]},
    }


def handle_tool(name: str, args: dict) -> Any:
    cfg = load_config()
    if name == "ma3_health":
        return {
            "product": __product__,
            "version": __version__,
            "target_ip": cfg.get("target_ip"),
            "osc_port": cfg.get("osc_port"),
        }
    if name == "ma3_scan":
        ips = [cfg.get("target_ip") or "127.0.0.1", "127.0.0.1"]
        extra = (args or {}).get("ip")
        if extra:
            ips.append(str(extra))
        return {"sessions": scan_hosts(list(dict.fromkeys(ips)), list(cfg.get("scan_ports") or [8000]))}
    if name == "ma3_set_target":
        cfg["target_ip"] = str(args["ip"])
        if args.get("osc_port") is not None:
            cfg["osc_port"] = int(args["osc_port"])
        save_config(cfg)
        return {"target_ip": cfg["target_ip"], "osc_port": cfg["osc_port"]}
    if name == "ma3_permissions":
        return cfg.get("permissions")
    if name == "ma3_cmd":
        cmd = str((args or {}).get("command") or "").strip()
        parsed = allowed(cmd, cfg["permissions"])
        send_cmd(str(cfg.get("target_ip") or "127.0.0.1"), int(cfg.get("osc_port") or 8000), cmd)
        return {
            "sent": True,
            "command": cmd,
            "function": parsed.function,
            "object_type": parsed.object_type,
            "action": parsed.action,
        }
    if name == "ma3_chat":
        return chat_reply(cfg, str((args or {}).get("message") or ""))
    if name == "ma3_update_check":
        return latest_release(str(cfg.get("github_repo") or "emrgim/MA3MCP"))
    if name == "ma3_keywords":
        return catalog()
    raise ValueError(f"unknown tool {name}")


def run_stdio() -> None:
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method")
        req_id = req.get("id")
        if method == "initialize":
            msg = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "ma3mcp", "version": __version__},
                },
            }
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            msg = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
        elif method == "tools/call":
            params = req.get("params") or {}
            try:
                payload = handle_tool(params.get("name"), params.get("arguments") or {})
                msg = _result(req_id, payload)
            except PermissionDenied as e:
                msg = _result(req_id, {"ok": False, "denied": True, "error": str(e)})
            except Exception as e:
                msg = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True},
                }
        else:
            if req_id is None:
                continue
            msg = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "method not found"}}
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()
