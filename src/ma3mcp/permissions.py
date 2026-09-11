"""Permission gate: user toggles per object type × action."""

from __future__ import annotations

from ma3mcp.grammar import ParsedCommand, parse_command


class PermissionDenied(PermissionError):
    def __init__(self, parsed: ParsedCommand):
        self.parsed = parsed
        super().__init__(
            f"denied action={parsed.action} object={parsed.object_type} function={parsed.function}"
        )


def allowed(command: str, matrix: dict[str, dict[str, bool]]) -> ParsedCommand:
    parsed = parse_command(command)
    flags = matrix.get(parsed.object_type) or matrix.get("unknown") or {}
    if not flags.get(parsed.action, False):
        raise PermissionDenied(parsed)
    return parsed
