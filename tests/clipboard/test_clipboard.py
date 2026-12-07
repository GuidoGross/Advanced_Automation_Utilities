from advanced_automation_utilities.clipboard import Clipboard
from advanced_automation_utilities.clipboard._clipboard_snapshot import _ClipboardSnapshot
import advanced_automation_utilities as _package
import advanced_automation_utilities.clipboard as _clipboard_package
import advanced_automation_utilities.clipboard.clipboard as _clipboard_module
import advanced_automation_utilities.clipboard._content as _content_module
import advanced_automation_utilities.clipboard._formats as _formats_module
import advanced_automation_utilities.clipboard._snapshot as _snapshot_module
import advanced_automation_utilities.clipboard._clipboard_action as _clipboard_action_module
import advanced_automation_utilities.clipboard._set as _set_module
from types import SimpleNamespace
from PIL import Image
from pathlib import Path
import pytest

@pytest.fixture
def fake_clipboard(monkeypatch):
    clipboard = SimpleNamespace(content = None, formats = (), data = {})
    monkeypatch.setattr(
        _set_module,
        "_set_clipboard_content",
        lambda content, format_name: setattr(clipboard, "content", (content, format_name))
    )
    monkeypatch.setattr(
        _set_module, "_set_clipboard_formats", lambda data: setattr(clipboard, "data", dict(data))
    )
    monkeypatch.setattr(
        _content_module,
        "_get_clipboard_content",
        lambda format_name = None: (
            clipboard.content if format_name is None else clipboard.data.get(format_name)
        )
    )
    monkeypatch.setattr(_formats_module, "_get_clipboard_formats", lambda: clipboard.formats)
    monkeypatch.setattr(
        _snapshot_module, "_get_clipboard_snapshot", lambda: tuple(clipboard.data.items())
    )
    return clipboard

def test_clipboard_delegates_content_action(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _clipboard_module,
        "_SetContent",
        lambda **arguments: SimpleNamespace(execute = lambda: calls.append(("set", arguments)))
    )
    assert Clipboard().set("text", format = "plain_text") is not None
    assert calls == [("set", {"content": "text", "format": "plain_text"})]

def test_clipboard_round_trips_supported_values(fake_clipboard):
    image = Image.new("RGBA", (2, 2), (10, 20, 30, 40))
    paths = (Path("first.txt"), Path("second.txt"))
    Clipboard().set("Clipboard text")
    assert fake_clipboard.content == ("Clipboard text", None)
    Clipboard().set(image)
    assert fake_clipboard.content == (image, None)
    Clipboard().set(paths)
    assert fake_clipboard.content == (paths, None)
    Clipboard().set(b"\x00\x01", format = "custom/example")
    assert fake_clipboard.content == (b"\x00\x01", "custom/example")

def test_clipboard_returns_content_and_formats(fake_clipboard):
    fake_clipboard.content = "clipboard"
    fake_clipboard.formats = ("plain_text", "html_text")
    assert Clipboard().content() == "clipboard"
    assert Clipboard().formats == ("plain_text", "html_text")

def test_clipboard_reads_a_named_format(fake_clipboard):
    fake_clipboard.data["custom/example"] = b"\x00\x01"
    assert Clipboard().content(format = "custom/example") == b"\x00\x01"

def test_clipboard_snapshot_is_not_exported():
    assert "ClipboardSnapshot" not in _package.__all__
    assert "ClipboardSnapshot" not in _clipboard_package.__all__
    assert not hasattr(_package, "ClipboardSnapshot")
    assert not hasattr(_clipboard_package, "ClipboardSnapshot")

def test_clipboard_snapshot_can_be_restored(fake_clipboard):
    fake_clipboard.data["custom/example"] = b"data"
    snapshot = Clipboard().snapshot
    fake_clipboard.data.clear()
    Clipboard().set(snapshot)
    assert fake_clipboard.data == {"custom/example": b"data"}

def test_clipboard_snapshot_validation_and_restore_errors(monkeypatch):
    restored = []
    monkeypatch.setattr(_set_module, "_set_clipboard_formats", restored.append)
    with pytest.raises(TypeError, match = "tuple"): _ClipboardSnapshot([("plain_text", b"text")])
    with pytest.raises(TypeError, match = "tuple"): _ClipboardSnapshot((("plain_text",),))
    with pytest.raises(TypeError, match = "format_name"): _ClipboardSnapshot((("", b"text"),))
    with pytest.raises(TypeError, match = "bytes"): _ClipboardSnapshot((("plain_text", "text"),))
    with pytest.raises(TypeError, match = "bytes"): _ClipboardSnapshot((("plain_text", b""),))
    with pytest.raises(ValueError, match = "unique"):
        _ClipboardSnapshot((("plain_text", b"one"), ("plain_text", b"two")))
    snapshot = _ClipboardSnapshot((("plain_text", b"text"),))
    with pytest.raises(ValueError, match = "cannot have a format"):
        _set_module._SetContent(snapshot, "plain_text").execute()
    with pytest.raises(ValueError, match = "no restorable formats"):
        _set_module._SetContent(_ClipboardSnapshot(()), None).execute()
    _set_module._SetContent(snapshot, None).execute()
    assert restored == [(("plain_text", b"text"),)]

def test_abstract_clipboard_action_probe():
    class ClipboardActionProbe(_clipboard_action_module._ClipboardAction):
        def execute(self): return super().execute()

    assert ClipboardActionProbe().execute() is None