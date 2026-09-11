from ma3mcp.updater import _newer


def test_newer():
    assert _newer("0.2.0", "0.1.0")
    assert not _newer("0.1.0", "0.1.0")
    assert not _newer("", "0.1.0")
