from ma3mcp.grammar import parse_command
from ma3mcp.permissions import PermissionDenied, allowed
from ma3mcp.grammar import DEFAULT_MATRIX


def test_delete_sequence():
    p = parse_command("Delete Sequence 1")
    assert p.action == "delete"
    assert p.object_type == "sequence"


def test_store_cue():
    p = parse_command("Store Cue 1")
    assert p.action == "create"
    assert p.object_type == "cue"


def test_fixture_at():
    p = parse_command("Fixture 1 At 75")
    assert p.object_type == "fixture"
    assert p.action == "programmer"


def test_delete_denied_by_default():
    try:
        allowed("Delete Group 1", DEFAULT_MATRIX)
        raise AssertionError("should deny")
    except PermissionDenied:
        pass


def test_list_group_allowed():
    p = allowed("List Group Thru 5", DEFAULT_MATRIX)
    assert p.action == "list"
    assert p.object_type == "group"


def test_store_allowed():
    p = allowed("Store Cue 1", DEFAULT_MATRIX)
    assert p.action == "create"


def test_shutdown_denied():
    try:
        allowed("ShutDown", DEFAULT_MATRIX)
        raise AssertionError("should deny")
    except PermissionDenied:
        pass


def test_camera_is_3d_object():
    p = parse_command("List Camera")
    assert p.object_type == "camera"
    assert p.action == "list"


def test_go_sequence():
    p = parse_command("Go+ Sequence 1")
    assert p.action == "playback"
    assert p.object_type == "sequence"
