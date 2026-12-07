from advanced_automation_utilities import KillSwitch
from advanced_automation_utilities._kill_switch_event import KILL_SWITCH_EVENT
import advanced_automation_utilities.kill_switch.kill_switch as _kill_switch_module
import advanced_automation_utilities.kill_switch._kill_switch_action as _kill_switch_action_module
import advanced_automation_utilities.kill_switch._activate as _activate_module
import advanced_automation_utilities.kill_switch._deactivate as _deactivate_module
import advanced_automation_utilities.backend.windows.kill_switch._kill_switch as _kill_switch_backend
from types import SimpleNamespace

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
    KILL_SWITCH_EVENT.set()
    captured = {}
    monkeypatch.setattr(
        _activate_module, "_enable_kill_switch", lambda keys: captured.setdefault("keys", keys)
    )
    _activate_module._Activate("ctrl", "shift", "k").execute()
    assert not KILL_SWITCH_EVENT.is_set()
    assert captured["keys"] == ["ctrl", "shift", "k"]

def test_kill_switch_deactivation_clears_abort_event_and_calls_backend(monkeypatch):
    KILL_SWITCH_EVENT.set()
    calls = []
    monkeypatch.setattr(_deactivate_module, "_disable_kill_switch", lambda: calls.append("deactivated"))
    _deactivate_module._Deactivate().execute()
    assert not KILL_SWITCH_EVENT.is_set()
    assert calls == ["deactivated"]

def test_abstract_kill_switch_action_probe():
    class KillSwitchActionProbe(_kill_switch_action_module._KillSwitchAction):
        def execute(self): return super().execute()

    assert KillSwitchActionProbe().execute() is None