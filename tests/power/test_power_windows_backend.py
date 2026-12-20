import advanced_automation_utilities.backend.windows.power._power as power_backend
from types import SimpleNamespace
import pytest

def test_power_backend_operations_delegate_to_the_expected_windows_api(monkeypatch):
    calls = []
    commands = []
    monkeypatch.setattr(
        power_backend, "_user32", SimpleNamespace(LockWorkStation = lambda: calls.append("lock") or 1)
    )
    monkeypatch.setattr(
        power_backend,
        "_powrprof",
        SimpleNamespace(SetSuspendState = lambda *arguments: calls.append(arguments) or 1)
    )
    monkeypatch.setattr(
        power_backend.subprocess,
        "run",
        lambda arguments, **_options: commands.append(arguments) or SimpleNamespace(returncode = 0)
    )
    power_backend._lock_screen()
    power_backend._sign_out()
    power_backend._sleep()
    power_backend._hibernate()
    power_backend._shutdown(12)
    power_backend._restart(34)
    assert calls == ["lock", (False, True, False)]
    assert commands == [
        ["shutdown", "/l"],
        ["shutdown", "/h"],
        ["shutdown", "/s", "/t", "12"],
        ["shutdown", "/r", "/t", "34"]
    ]

@pytest.mark.parametrize(
    "operation_name", ["_lock_screen", "_sign_out", "_sleep", "_hibernate", "_shutdown", "_restart"]
)
def test_power_backend_reports_operations_rejected_by_windows(operation_name, monkeypatch):
    monkeypatch.setattr(power_backend, "_user32", SimpleNamespace(LockWorkStation = lambda: 0))
    monkeypatch.setattr(power_backend, "_powrprof", SimpleNamespace(SetSuspendState = lambda *_: 0))
    monkeypatch.setattr(power_backend.ctypes, "get_last_error", lambda: 5)
    monkeypatch.setattr(
        power_backend.subprocess,
        "run",
        lambda *_arguments, **_options: SimpleNamespace(returncode = 5, stderr = "Access denied.")
    )
    with pytest.raises(OSError): getattr(power_backend, operation_name)()