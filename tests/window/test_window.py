from advanced_automation_utilities import Window
from advanced_automation_utilities.exceptions import WindowNotFoundError
import advanced_automation_utilities.window.window as _window_module
import advanced_automation_utilities.window._active_window_title as _active_window_title_module
import advanced_automation_utilities.window._window_action as _window_action_module
import advanced_automation_utilities.window._resize as _resize_module
import advanced_automation_utilities.window._move as _move_module
import advanced_automation_utilities.window._minimize as _minimize_module
import advanced_automation_utilities.window._restore as _restore_module
import advanced_automation_utilities.window._activate as _activate_module
import advanced_automation_utilities.window._maximize as _maximize_module
import advanced_automation_utilities.window._close as _close_module
from types import SimpleNamespace
import pytest

class _FakeWindow:
    def __init__(self):
        self.open_windows = set()
        self.calls = []

    def _act(self, action, title):
        if title not in self.open_windows:
            raise WindowNotFoundError(f"Window with title \"{title}\" not found.")
        self.calls.append((action, title))

@pytest.fixture
def fake_window(monkeypatch):
    window = _FakeWindow()

    def create_operation(action):
        return lambda title, *arguments, **keyword_arguments: window._act(action, title)

    for module, attribute, action in (
        (_activate_module, "_activate_window", "activate"),
        (_close_module, "_close_window", "close"),
        (_maximize_module, "_maximize_window", "maximize"),
        (_minimize_module, "_minimize_window", "minimize"),
        (_move_module, "_move_window", "move"),
        (_resize_module, "_resize_window", "resize"),
        (_restore_module, "_restore_window", "restore")
    ): monkeypatch.setattr(module, attribute, create_operation(action))
    return window

def test_window_delegates_actions(monkeypatch):
    calls = []

    def create_action(action_name):
        return lambda **arguments: SimpleNamespace(
            execute = lambda: calls.append((action_name, arguments))
        )

    for attribute, action_name in (
        ("_Resize", "resize"),
        ("_Move", "move"),
        ("_Minimize", "minimize"),
        ("_Restore", "restore"),
        ("_Activate", "activate"),
        ("_Maximize", "maximize"),
        ("_Close", "close")
    ): monkeypatch.setattr(_window_module, attribute, create_action(action_name))
    Window().resize("title", 800, 600).move("title", 10, 20).minimize("title")
    Window().restore("title").activate("title").maximize("title").close("title")
    assert calls == [
        ("resize", {"window_title": "title", "width": 800, "height": 600}),
        ("move", {"window_title": "title", "x": 10, "y": 20}),
        ("minimize", {"window_title": "title"}),
        ("restore", {"window_title": "title"}),
        ("activate", {"window_title": "title"}),
        ("maximize", {"window_title": "title"}),
        ("close", {"window_title": "title"})
    ]

def test_window_actions_operate_on_existing_windows(fake_window):
    fake_window.open_windows.add("Notepad")
    Window().resize("Notepad", 800, 600).move("Notepad", 0, 0).minimize("Notepad")
    Window().restore("Notepad").activate("Notepad").maximize("Notepad").close("Notepad")
    assert fake_window.calls == [
        ("resize", "Notepad"),
        ("move", "Notepad"),
        ("minimize", "Notepad"),
        ("restore", "Notepad"),
        ("activate", "Notepad"),
        ("maximize", "Notepad"),
        ("close", "Notepad")
    ]

def test_window_close_only_acts_once_for_duplicate_titles(fake_window):
    fake_window.open_windows.add("Untitled - Notepad")
    Window().close("Untitled - Notepad")
    assert len(fake_window.calls) == 1

def test_window_returns_active_title(monkeypatch):
    monkeypatch.setattr(_active_window_title_module, "_get_active_window_title", lambda: "active window")
    assert Window().active_window_title == "active window"

def test_abstract_window_action_probe():
    class WindowActionProbe(_window_action_module._WindowAction):
        def execute(self): return super().execute()

    assert WindowActionProbe().execute() is None