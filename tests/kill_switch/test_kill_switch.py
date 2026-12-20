from advanced_automation_utilities import KillSwitch
from advanced_automation_utilities._kill_switch_event import _KILL_SWITCH_EVENT
import advanced_automation_utilities.kill_switch.kill_switch as _kill_switch_module
import advanced_automation_utilities.kill_switch._kill_switch_action as _kill_switch_action_module
import advanced_automation_utilities.kill_switch._activate as _activate_module
import advanced_automation_utilities.kill_switch._deactivate as _deactivate_module
import advanced_automation_utilities.backend.windows.kill_switch._kill_switch as _kill_switch_backend
from types import SimpleNamespace
import pytest

def test_kill_switch_is_active_by_default(): assert _kill_switch_backend._is_enabled()

def test_kill_switch_delegates_activation_and_deactivation(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _kill_switch_module,
        "_Activate",
        lambda *keys: SimpleNamespace(execute = lambda: calls.append(("activate", keys)))
    )
    monkeypatch.setattr(
        _kill_switch_module,
        "_Deactivate",
        lambda: SimpleNamespace(execute = lambda: calls.append(("deactivate",)))
    )
    KillSwitch().activate().deactivate()
    assert calls == [("activate", ("ctrl", "shift", "alt", "k")), ("deactivate",)]

def test_kill_switch_activation_clears_previous_abort_event(monkeypatch):
    _KILL_SWITCH_EVENT.set()
    captured = {}
    monkeypatch.setattr(
        _activate_module, "_enable_kill_switch", lambda keys: captured.setdefault("keys", keys)
    )
    _activate_module._Activate("ctrl", "shift", "k").execute()
    assert not _KILL_SWITCH_EVENT.is_set()
    assert captured["keys"] == ("ctrl", "shift", "k")

def test_kill_switch_deactivation_clears_abort_event_and_calls_backend(monkeypatch):
    _KILL_SWITCH_EVENT.set()
    calls = []
    monkeypatch.setattr(_deactivate_module, "_disable_kill_switch", lambda: calls.append("deactivated"))
    _deactivate_module._Deactivate().execute()
    assert not _KILL_SWITCH_EVENT.is_set()
    assert calls == ["deactivated"]

@pytest.mark.parametrize("method_name", ["activate", "deactivate"])
def test_kill_switch_can_be_reset_after_it_is_triggered(method_name, monkeypatch):
    monkeypatch.setattr(_activate_module, "_enable_kill_switch", lambda keys: None)
    monkeypatch.setattr(_deactivate_module, "_disable_kill_switch", lambda: None)
    _KILL_SWITCH_EVENT.set()
    try:
        getattr(KillSwitch(), method_name)()
        assert not _KILL_SWITCH_EVENT.is_set()
    finally: _KILL_SWITCH_EVENT.clear()

@pytest.mark.parametrize("keys", [("contrl", "k"), ("ctrl", "not-a-key")], ids = ["modifier", "main-key"])
def test_kill_switch_rejects_invalid_keys_without_changing_the_shortcut(keys, monkeypatch):
    calls = []
    monkeypatch.setattr(_activate_module, "_enable_kill_switch", calls.append)
    with pytest.raises(KeyError, match = "not valid or supported"): KillSwitch().activate(*keys)
    assert calls == []

def test_abstract_kill_switch_action_probe():
    class KillSwitchActionProbe(_kill_switch_action_module._KillSwitchAction):
        def execute(self): return super().execute()

    assert KillSwitchActionProbe().execute() is None