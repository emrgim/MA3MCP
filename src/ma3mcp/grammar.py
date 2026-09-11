"""grandMA3 command-line grammar for MCP3 permission gates.

Object types and function keywords are taken from the official 2.4 manual:
https://help.malighting.com/grandMA3/2.4/HTML/csk_parent_child.html
https://help.malighting.com/grandMA3/2.4/HTML/csk_general_keywords.html
https://help.malighting.com/grandMA3/2.4/HTML/command_syntax_keywords.html

Do not invent extra objects. Unknown tokens → action 'other', object 'unknown'.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# ShowData tree (manual Hierarchical Structure of Objects) plus pool objects
# used in command syntax (Group, Preset, Sequence, Page, Executor, …).
OBJECT_ALIASES: dict[str, str] = {
    "fixture": "fixture",
    "channel": "fixture",
    "group": "group",
    "preset": "preset",
    "sequence": "sequence",
    "sequ": "sequence",
    "cue": "cue",
    "page": "page",
    "executor": "executor",
    "exec": "executor",
    "macro": "macro",
    "plugin": "plugin",
    "world": "world",
    "filter": "filter",
    "layout": "layout",
    "view": "view",
    "viewbutton": "view",
    "appearance": "appearance",
    "timecode": "timecode",
    "timer": "timer",
    "stage": "stage",
    "fixturetype": "patch",
    "patch": "patch",
    "datapool": "datapool",
    "user": "user",
    "userprofile": "user",
    "station": "station",
    "camera": "camera",
    "sound": "sound",
    "bitmap": "media",
    "video": "media",
    "mvr": "showfile",
    "showdata": "showfile",
}

OBJECT_TYPES: tuple[str, ...] = (
    "fixture",
    "group",
    "preset",
    "sequence",
    "cue",
    "page",
    "executor",
    "macro",
    "plugin",
    "world",
    "filter",
    "layout",
    "view",
    "appearance",
    "timecode",
    "timer",
    "stage",
    "patch",
    "datapool",
    "user",
    "station",
    "camera",
    "sound",
    "media",
    "showfile",
    "programmer",
    "unknown",
)

# Function keywords (verbs) → permission action.
# Delete family is always 'delete'. Update/CueUpdate → 'update'.
# NewShow/Load/Save → 'showfile'. Go+/Goto → 'playback'.
ACTION_ALIASES: dict[str, str] = {
    "delete": "delete",
    "deleteglobalvariable": "delete",
    "deleteuservariable": "delete",
    "deleteotherversion": "delete",
    "cut": "delete",
    "cleanup": "delete",
    "update": "update",
    "updatecontent": "update",
    "cueupdate": "update",
    "edit": "update",
    "editsetting": "update",
    "editrecipe": "update",
    "label": "update",
    "assign": "update",
    "move": "update",
    "clone": "update",
    "copy": "create",
    "store": "create",
    "autostore": "create",
    "autocreate": "create",
    "list": "list",
    "export": "list",
    "go+": "playback",
    "go-": "playback",
    "goto": "playback",
    "gofastforward": "playback",
    "gofastbackward": "playback",
    "off": "playback",
    "on": "playback",
    "toggle": "playback",
    "flash": "playback",
    "temp": "playback",
    "top": "playback",
    "pause": "playback",
    "patch": "patch",
    "park": "patch",
    "unpark": "patch",
    "save": "showfile",
    "saveshow": "showfile",
    "load": "showfile",
    "newshow": "showfile",
    "import": "showfile",
    "clear": "programmer",
    "clearall": "programmer",
    "clearactive": "programmer",
    "clearselection": "programmer",
    "lua": "plugin",
    "call": "plugin",
}

ACTIONS: tuple[str, ...] = (
    "list",
    "create",
    "update",
    "delete",
    "playback",
    "patch",
    "showfile",
    "programmer",
    "plugin",
    "other",
)

# Default: nothing destructive. User enables in admin UI.
DEFAULT_MATRIX: dict[str, dict[str, bool]] = {
    obj: {
        "list": True,
        "create": False,
        "update": False,
        "delete": False,
        "playback": obj in ("sequence", "cue", "page", "executor", "programmer"),
        "patch": False,
        "showfile": False,
        "programmer": obj == "programmer",
        "plugin": False,
        "other": False,
    }
    for obj in OBJECT_TYPES
}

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
    return t


def parse_command(raw: str) -> ParsedCommand:
    """First function keyword + first object keyword. Official syntax: [Function][Object]."""
    text = raw.strip()
    if not text:
        return ParsedCommand(raw=raw, function="", object_type="unknown", action="other")
    # Drop leading Lua "..." wrapper so inner MA syntax can still be gated.
    tokens = [_norm(t) for t in _TOKEN.findall(text)]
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
    if action == "programmer":
        object_type = "programmer"
    if action == "showfile" and object_type == "unknown":
        object_type = "showfile"
    if action == "patch" and object_type == "unknown":
        object_type = "patch"
    if action == "plugin" and object_type == "unknown":
        object_type = "plugin"
    if not function and tokens:
        # Bare "Fixture 1 At 75" → programmer/update on fixture
        if tokens[0] in OBJECT_ALIASES:
            object_type = OBJECT_ALIASES[tokens[0]]
            action = "programmer" if object_type == "fixture" else "update"
            function = tokens[0]
    return ParsedCommand(raw=raw, function=function, object_type=object_type, action=action)
