"""grandMA3 command-line grammar for MCP3 permission gates.

Source: official 2.4 General Keywords (356 entries) + Option Keywords.
https://help.malighting.com/grandMA3/2.4/HTML/csk_general_keywords.html
https://help.malighting.com/grandMA3/2.4/HTML/command_syntax_keywords.html

Any official command-line string is sent via OSC /cmd. This module only
classifies [Function][Object] for the permission matrix.
3D Viewer UI (Setup/haze/Priority) is not command line — Camera/Stage/Mesh/RenderQuality are.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ma3mcp.keywords_official import (
    ACTION_ALIASES,
    ACTIONS,
    DEFAULT_MATRIX,
    OBJECT_ALIASES,
    OBJECT_TYPES,
    SYNTAX,
)

_TOKEN = re.compile(r"[A-Za-z+<>#-]+|\d+(?:\.\d+)*")


@dataclass(frozen=True)
class ParsedCommand:
    raw: str
    function: str
    object_type: str
    action: str


def _norm(token: str) -> str:
    t = token.strip().lower()
    t = t.replace(">>>", "gofastforward").replace("<<<", "gofastbackward")
    t = t.replace("goplus", "go+").replace("gominus", "go-")
    return t


def parse_command(raw: str) -> ParsedCommand:
    """Official syntax: [Function][Object]. Option keywords (/Merge …) are ignored."""
    text = raw.strip()
    if not text:
        return ParsedCommand(raw=raw, function="", object_type="unknown", action="other")
    tokens = [_norm(t) for t in _TOKEN.findall(text)]
    tokens = [t for t in tokens if t and t not in SYNTAX and not t.startswith("/")]
    function = ""
    action = "other"
    object_type = "unknown"
    for tok in tokens:
        if tok in ACTION_ALIASES and not function:
            function = tok
            action = ACTION_ALIASES[tok]
            continue
        if tok in OBJECT_ALIASES:
            object_type = OBJECT_ALIASES[tok]
            break
    if action == "programmer" and object_type == "unknown":
        object_type = "programmer"
    if action == "showfile" and object_type == "unknown":
        object_type = "showfile"
    if action == "patch" and object_type == "unknown":
        object_type = "patch"
    if action == "plugin" and object_type == "unknown":
        object_type = "plugin"
    if action == "system" and object_type == "unknown":
        object_type = "station"
    if action == "chat" and object_type == "unknown":
        object_type = "station"
    if action == "stationcmd" and object_type == "unknown":
        object_type = "station"
    if action == "timecode" and object_type == "unknown":
        object_type = "timecode"
    if action == "view" and object_type == "unknown":
        object_type = "view"
    if not function and tokens:
        if tokens[0] in OBJECT_ALIASES:
            object_type = OBJECT_ALIASES[tokens[0]]
            action = "programmer" if object_type in ("fixture", "programmer") else "update"
            function = tokens[0]
    return ParsedCommand(raw=raw, function=function, object_type=object_type, action=action)


def catalog() -> dict:
    return {
        "source": "https://help.malighting.com/grandMA3/2.4/HTML/csk_general_keywords.html",
        "functions": sorted(ACTION_ALIASES),
        "objects": sorted(OBJECT_ALIASES),
        "actions": list(ACTIONS),
        "object_types": list(OBJECT_TYPES),
        "syntax_skipped": sorted(SYNTAX),
    }
