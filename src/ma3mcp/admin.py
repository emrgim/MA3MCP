"""Local admin HTTP UI. Bind 127.0.0.1 by default. Auth = MCP API key header or query."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from ma3mcp import __version__
from ma3mcp.config import load_config, save_config
from ma3mcp.grammar import ACTIONS, OBJECT_TYPES
from ma3mcp.chat import reply as chat_reply
from ma3mcp.osc_client import send_cmd
from ma3mcp.permissions import PermissionDenied, allowed
from ma3mcp.scan import scan as scan_hosts
from ma3mcp.updater import apply_update, latest_release

WEB = Path(__file__).parent / "web"


def _cfg():
    return load_config()


class Handler(BaseHTTPRequestHandler):
    server_version = f"MCP3/{__version__}"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[admin] {self.address_string()} {fmt % args}", flush=True)

    def _auth_ok(self) -> bool:
        if self.client_address[0] in ("127.0.0.1", "::1"):
            return True
        cfg = _cfg()
        key = cfg.get("mcp_api_key") or ""
        if not key:
            return True
        hdr = self.headers.get("Authorization", "")
        if hdr.lower().startswith("bearer ") and hdr.split(" ", 1)[1].strip() == key:
            return True
        q = parse_qs(urlparse(self.path).query)
        return q.get("key", [None])[0] == key

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._file(WEB / "index.html", "text/html; charset=utf-8")
            return
        if path == "/api/config":
            if not self._auth_ok():
                return self._err(401, "unauthorized")
            cfg = dict(_cfg())
            # never echo full keys to logs; UI may show last 4
            return self._json(self._public_config(cfg))
        if path == "/api/scan":
            if not self._auth_ok():
                return self._err(401, "unauthorized")
            cfg = _cfg()
            ips = [cfg.get("target_ip") or "127.0.0.1", "127.0.0.1"]
            extra = parse_qs(urlparse(self.path).query).get("ip", [])
            ips.extend(extra)
            uniq = list(dict.fromkeys(ips))
            return self._json({"sessions": scan_hosts(uniq, list(cfg.get("scan_ports") or [8000]))})
        if path == "/api/update":
            if not self._auth_ok():
                return self._err(401, "unauthorized")
            cfg = _cfg()
            try:
                return self._json(latest_release(str(cfg.get("github_repo") or "emrgim/MA3MCP")))
            except Exception as e:
                return self._json({"error": str(e)}, 502)
        self._err(404, "not found")

    def do_POST(self) -> None:  # noqa: N802
        if not self._auth_ok():
            return self._err(401, "unauthorized")
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return self._err(400, "bad json")
        if path == "/api/config":
            cfg = _cfg()
            for k in (
                "mcp_api_key",
                "openai_api_key",
                "openai_compatible_base_url",
                "openai_compatible_api_key",
                "target_ip",
                "osc_port",
                "admin_bind",
                "admin_port",
                "github_repo",
                "chat_channel",
                "openai_model",
            ):
                if k in body:
                    cfg[k] = body[k]
            if "scan_ports" in body and isinstance(body["scan_ports"], list):
                cfg["scan_ports"] = [int(p) for p in body["scan_ports"]]
            if "permissions" in body and isinstance(body["permissions"], dict):
                cfg["permissions"] = body["permissions"]
            if "auto_update" in body:
                cfg["auto_update"] = bool(body["auto_update"])
            if "chat_echo_console" in body:
                cfg["chat_echo_console"] = bool(body["chat_echo_console"])
            save_config(cfg)
            return self._json({"ok": True, "config": self._public_config(cfg)})
        if path == "/api/cmd":
            cmd = str(body.get("command") or "").strip()
            cfg = _cfg()
            try:
                parsed = allowed(cmd, cfg["permissions"])
            except PermissionDenied as e:
                return self._json({"ok": False, "denied": True, "error": str(e)}, 403)
            send_cmd(str(cfg.get("target_ip") or "127.0.0.1"), int(cfg.get("osc_port") or 8000), cmd)
            return self._json(
                {
                    "ok": True,
                    "sent": True,
                    "function": parsed.function,
                    "object_type": parsed.object_type,
                    "action": parsed.action,
                }
            )
        if path == "/api/update":
            cfg = _cfg()
            repo = str(cfg.get("github_repo") or "emrgim/MA3MCP")
            tag = body.get("tag")
            return self._json(apply_update(repo, str(tag) if tag else None))
        if path == "/api/chat":
            text = str(body.get("message") or "").strip()
            if not text:
                return self._err(400, "empty message")
            try:
                return self._json(chat_reply(_cfg(), text))
            except Exception as e:
                return self._json({"error": str(e)}, 502)
        self._err(404, "not found")

    def _public_config(self, cfg: dict) -> dict:
        def mask(v: str) -> str:
            if not v:
                return ""
            if len(v) <= 8:
                return "••••"
            return v[:4] + "…" + v[-4:]

        return {
            "mcp_api_key": cfg.get("mcp_api_key") or "",
            "openai_api_key_set": bool(cfg.get("openai_api_key")),
            "openai_api_key_mask": mask(str(cfg.get("openai_api_key") or "")),
            "openai_compatible_base_url": cfg.get("openai_compatible_base_url") or "",
            "openai_compatible_api_key_set": bool(cfg.get("openai_compatible_api_key")),
            "target_ip": cfg.get("target_ip"),
            "osc_port": cfg.get("osc_port"),
            "admin_bind": cfg.get("admin_bind"),
            "admin_port": cfg.get("admin_port"),
            "scan_ports": cfg.get("scan_ports"),
            "permissions": cfg.get("permissions"),
            "object_types": list(OBJECT_TYPES),
            "actions": list(ACTIONS),
            "version": __version__,
            "github_repo": cfg.get("github_repo"),
            "auto_update": bool(cfg.get("auto_update")),
            "chat_echo_console": bool(cfg.get("chat_echo_console")),
            "chat_channel": cfg.get("chat_channel"),
            "openai_model": cfg.get("openai_model"),
        }

    def _file(self, path: Path, ctype: str) -> None:
        if not path.is_file():
            return self._err(404, "missing ui")
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, obj: dict, status: int = 200) -> None:
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _err(self, status: int, msg: str) -> None:
        self._json({"error": msg}, status)


def serve_admin(bind: str, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((bind, port), Handler)
