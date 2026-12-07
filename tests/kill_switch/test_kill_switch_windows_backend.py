import advanced_automation_utilities.backend.windows.kill_switch._kill_switch as _kill_switch_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_hook as _keyboard_hook_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_utilities as _keyboard_utilities_backend

def test_kill_switch_backend_configures_shortcut_and_installs_hook(monkeypatch):
    ensure_calls = []
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_key", 0)
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_modifiers", [])
    monkeypatch.setattr(
        _keyboard_utilities_backend,
        "_get_virtual_key_code",
        lambda key: {"ctrl": (17, 0), "k": (75, 0), "bad": None}.get(key)
    )
    monkeypatch.setattr(_keyboard_hook_backend, "_ensure_hook", lambda: ensure_calls.append("ensure"))
    _kill_switch_backend._enable_kill_switch(["ctrl", "bad", "k"])
    assert _kill_switch_backend._kill_switch_enabled is True
    assert _kill_switch_backend._kill_switch_key == 75
    assert _kill_switch_backend._kill_switch_modifiers == [17]
    assert ensure_calls == ["ensure"]

def test_kill_switch_backend_disables_shortcut_and_unhooks_when_idle(monkeypatch):
    unhook_calls = []
    monkeypatch.setattr(_keyboard_hook_backend, "_unhook_if_idle", lambda: unhook_calls.append("unhook"))
    monkeypatch.setattr(_kill_switch_backend, "_kill_switch_enabled", True)
    _kill_switch_backend._disable_kill_switch()
    assert _kill_switch_backend._kill_switch_enabled is False
    assert unhook_calls == ["unhook"]