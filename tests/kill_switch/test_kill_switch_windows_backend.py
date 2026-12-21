import advanced_automation_utilities.backend.windows.kill_switch._kill_switch as _kill_switch_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_hook as _keyboard_hook_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_utilities as _keyboard_utilities_backend
from types import SimpleNamespace

def test_kill_switch_backend_configures_shortcut_and_installs_hook(monkeypatch):
    ensure_calls = []
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_keys", ())
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_modifiers", [])
    monkeypatch.setattr(
        _keyboard_utilities_backend,
        "_get_virtual_key_code",
        lambda key: {"k": (75, 0)}[key]
    )
    monkeypatch.setattr(_keyboard_hook_backend, "_ensure_hook", lambda: ensure_calls.append("ensure"))
    _kill_switch_backend._enable_kill_switch(("ctrl", "k"))
    assert _kill_switch_backend._kill_switch_enabled is True
    assert _kill_switch_backend._kill_switch_keys == (75,)
    assert _kill_switch_backend._kill_switch_modifiers == [(0xA2, 0xA3)]
    assert ensure_calls == ["ensure"]

def test_kill_switch_backend_matches_generic_keys_on_both_sides_of_the_keyboard(monkeypatch):
    triggered = []
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_keys", ())
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_modifiers", [])
    monkeypatch.setattr(_kill_switch_backend, "_trigger_kill_switch", lambda: triggered.append(True))
    monkeypatch.setattr(_keyboard_hook_backend, "_ensure_hook", lambda: None)
    monkeypatch.setattr(_keyboard_hook_backend, "_key_states", {0xA3: True})
    monkeypatch.setattr(
        _keyboard_utilities_backend, "_user32", SimpleNamespace(GetAsyncKeyState = lambda _virtual_key: 0)
    )
    _kill_switch_backend._enable_kill_switch(("ctrl", "shift"))
    assert _kill_switch_backend._handle_key_down(0xA0) is True
    assert _kill_switch_backend._handle_key_down(0xA1) is True
    assert _kill_switch_backend._handle_key_down(0x41) is False
    _keyboard_hook_backend._key_states[0xA3] = False
    assert _kill_switch_backend._handle_key_down(0xA1) is False
    assert triggered == [True, True]

def test_kill_switch_backend_disables_shortcut_and_unhooks_when_idle(monkeypatch):
    unhook_calls = []
    monkeypatch.setattr(_keyboard_hook_backend, "_unhook_if_idle", lambda: unhook_calls.append("unhook"))
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_enabled", True)
    _kill_switch_backend._disable_kill_switch()
    assert _kill_switch_backend._kill_switch_enabled is False
    assert unhook_calls == ["unhook"]