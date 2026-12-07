from advanced_automation_utilities import Power
import advanced_automation_utilities.power.power as _power_module
import advanced_automation_utilities.power._power_action as _power_action_module
import advanced_automation_utilities.power._lock_screen as _lock_screen_module
import advanced_automation_utilities.power._sleep as _sleep_module
import advanced_automation_utilities.power._sign_out as _sign_out_module
import advanced_automation_utilities.power._hibernate as _hibernate_module
import advanced_automation_utilities.power._shutdown as _shutdown_module
import advanced_automation_utilities.power._restart as _restart_module
from types import SimpleNamespace
import pytest

def test_power_delegates_actions(monkeypatch):
    calls = []

    def create_action(action_name):
        return lambda **arguments: SimpleNamespace(
            execute = lambda: calls.append((action_name, arguments))
        )

    for attribute, action_name in (("_LockScreen", "lock_screen"), ("_SignOut", "sign_out"), ("_Sleep", "sleep"), ("_Hibernate", "hibernate"), ("_Shutdown", "shutdown"), ("_Restart", "restart")):
        monkeypatch.setattr(_power_module, attribute, create_action(action_name))
    Power().lock_screen().sign_out().sleep().hibernate().shutdown(1).restart(2)
    assert calls == [
        ("lock_screen", {}),
        ("sign_out", {}),
        ("sleep", {}),
        ("hibernate", {}),
        ("shutdown", {"delay": 1}),
        ("restart", {"delay": 2})
    ]

def test_power_actions_execute_backend_operations(monkeypatch):
    calls = []
    for module, attribute, action in ((_lock_screen_module, "_lock_screen", "lock_screen"), (_sign_out_module, "_sign_out", "sign_out"), (_sleep_module, "_sleep", "sleep"), (_hibernate_module, "_hibernate", "hibernate")):
        monkeypatch.setattr(module, attribute, lambda action=action: calls.append(action))
    _lock_screen_module._LockScreen().execute()
    _sign_out_module._SignOut().execute()
    _sleep_module._Sleep().execute()
    _hibernate_module._Hibernate().execute()
    assert calls == ["lock_screen", "sign_out", "sleep", "hibernate"]

@pytest.mark.parametrize(
    "action_class, module, backend_name",
    [
        (_shutdown_module._Shutdown, _shutdown_module, "_shutdown"),
        (_restart_module._Restart, _restart_module, "_restart")
    ]
)
def test_power_restart_and_shutdown_pass_delays(action_class, module, backend_name, monkeypatch):
    captured = {}
    monkeypatch.setattr(module, backend_name, lambda delay: captured.setdefault("delay", delay))
    action_class(delay = 30).execute()
    assert captured["delay"] == 30

@pytest.mark.parametrize("action_class", (_shutdown_module._Shutdown, _restart_module._Restart))
def test_power_restart_and_shutdown_reject_negative_delays(action_class):
    with pytest.raises(ValueError): action_class(delay = -1)

def test_abstract_power_action_probe():
    class PowerActionProbe(_power_action_module._PowerAction):
        def execute(self): return super().execute()

    assert PowerActionProbe().execute() is None