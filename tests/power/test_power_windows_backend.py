from types import SimpleNamespace
import advanced_automation_utilities.backend.windows.power._power as power_backend

def test_power_backend_power_operations_delegate_to_the_expected_windows_api(monkeypatch):
    calls = []
    user32 = SimpleNamespace(LockWorkStation = lambda: calls.append(("lock",)))
    powrprof = SimpleNamespace(SetSuspendState = lambda *arguments: calls.append(("sleep", *arguments)))
    subprocess_calls = []
    fake_subprocess = SimpleNamespace(
        CREATE_NO_WINDOW = 91,
        run = lambda arguments, **kwargs: subprocess_calls.append((arguments, kwargs))
    )
    monkeypatch.setattr(power_backend, "_user32", user32)
    monkeypatch.setattr(power_backend, "_powrprof", powrprof)
    monkeypatch.setattr(power_backend, "subprocess", fake_subprocess)
    power_backend._lock_screen()
    power_backend._sign_out()
    power_backend._sleep()
    power_backend._hibernate()
    power_backend._shutdown(12)
    power_backend._restart(34)
    assert calls == [("lock",), ("sleep", False, True, False)]
    assert subprocess_calls == [
        (["shutdown", "/l"], {"creationflags": 91}),
        (["shutdown", "/h"], {"creationflags": 91}),
        (["shutdown", "/s", "/t", "12"], {"creationflags": 91}),
        (["shutdown", "/r", "/t", "34"], {"creationflags": 91})
    ]