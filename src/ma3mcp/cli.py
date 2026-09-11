"""ma3mcp CLI — Linux/macOS/Windows entry point."""

from __future__ import annotations

import argparse
import sys
import threading
import time

from ma3mcp import __product__, __version__
from ma3mcp.admin import serve_admin
from ma3mcp.config import config_path, load_config
from ma3mcp.mcp_server import run_stdio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ma3mcp", description=f"{__product__} grandMA3 MCP")
    parser.add_argument("--version", action="version", version=f"{__product__} {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve", help="Admin UI (and keep process alive)")
    p_serve.add_argument("--bind", default=None)
    p_serve.add_argument("--port", type=int, default=None)

    sub.add_parser("mcp", help="stdio MCP for Hermes/Claude")
    sub.add_parser("config", help="Print config path")

    args = parser.parse_args(argv)
    if args.cmd == "config":
        print(config_path())
        return 0
    if args.cmd == "mcp":
        run_stdio()
        return 0
    if args.cmd == "serve":
        cfg = load_config()
        bind = args.bind or cfg.get("admin_bind") or "127.0.0.1"
        port = args.port or int(cfg.get("admin_port") or 7733)
        httpd = serve_admin(bind, port)
        print(f"{__product__} admin http://{bind}:{port}/", flush=True)
        print(f"config {config_path()}", flush=True)
        print(f"repo https://github.com/{cfg.get('github_repo') or 'emrgim/MA3MCP'}", flush=True)
        threading.Thread(target=_auto_update_loop, daemon=True).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            httpd.shutdown()
        return 0
    return 1


def _auto_update_loop() -> None:
    from ma3mcp.updater import apply_update, latest_release

    while True:
        time.sleep(3600)
        cfg = load_config()
        if not cfg.get("auto_update"):
            continue
        repo = str(cfg.get("github_repo") or "emrgim/MA3MCP")
        try:
            info = latest_release(repo)
            if info.get("update_available"):
                apply_update(repo, info.get("tag"))
        except Exception as e:
            print(f"[auto-update] {e}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
