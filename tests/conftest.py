from tests.fakes import FakeSystemKernel32, FakeSystemUser32
import advanced_automation_utilities.backend.windows.clipboard._clipboard as _clipboard_backend
import advanced_automation_utilities.backend.windows.window._window as _window_backend
import advanced_automation_utilities.backend.windows.power._power as _power_backend
import advanced_automation_utilities.task as _task_module
from hypothesis import settings, HealthCheck
import os
import pytest

settings.register_profile(
    "development",
    max_examples = 100,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.register_profile(
    "pre_commit",
    max_examples = 250,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.register_profile(
    "post_commit",
    max_examples = 1_000,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "development"))

@pytest.fixture
def fake_windows_apis(monkeypatch):
    kernel32 = FakeSystemKernel32()
    user32 = FakeSystemUser32()
    monkeypatch.setattr(_clipboard_backend, "_kernel32", kernel32)
    monkeypatch.setattr(_clipboard_backend, "_user32", user32)
    monkeypatch.setattr(_window_backend, "_user32", user32)
    monkeypatch.setattr(_power_backend, "_user32", user32)
    return user32, kernel32

@pytest.fixture
def active_task():
    tokens = []
    yield lambda task: tokens.append(_task_module._ACTIVE_TASK.set(task))
    for token in reversed(tokens): _task_module._ACTIVE_TASK.reset(token)