from advanced_automation_utilities.timing import Timing, measure_time
from advanced_automation_utilities.timing._wait import _Wait
from advanced_automation_utilities.timing._wait_until import _WaitUntil
from advanced_automation_utilities._kill_switch_event import KILL_SWITCH_EVENT
import advanced_automation_utilities.timing.timing as timing_module
import advanced_automation_utilities.timing._timing_action as timing_action_module
import advanced_automation_utilities.timing._wait_random as wait_random_module
import advanced_automation_utilities.timing._wait_until as wait_until_module
from types import SimpleNamespace
import pytest
import threading
import time

def test_timing_facade_and_wait_random(monkeypatch):
    recorded_waits = []
    recorded_wait_until = []
    monkeypatch.setattr(
        timing_module,
        "_WaitRandom",
        lambda *arguments, **keyword_arguments: SimpleNamespace(
            execute = lambda: recorded_waits.append((arguments, keyword_arguments))
        )
    )
    monkeypatch.setattr(
        timing_module,
        "_WaitUntil",
        lambda *arguments, **keyword_arguments: SimpleNamespace(
            execute = lambda: recorded_wait_until.append(keyword_arguments) or True
        )
    )
    assert timing_module.Timing().wait_random(1, 2) is None
    assert timing_module.Timing().wait_until(lambda: True, additional_wait = 0.5) is True
    monkeypatch.setattr(timing_module, "_GetTime", lambda: SimpleNamespace(execute = lambda: 1.5))
    assert timing_module.Timing().time == 1.5
    assert recorded_waits == [((), {"minimum_duration": 1, "maximum_duration": 2})]
    assert recorded_wait_until[0]["additional_wait"] == 0.5
    with pytest.raises(ValueError, match = "Minimum duration"): wait_random_module._WaitRandom(2, 1)

def test_wait_random_executes_the_randomized_duration(monkeypatch):
    durations = []
    waits = []
    stop_event = threading.Event()

    class FakeWait:
        def __init__(self, duration): durations.append(duration)

        def execute(self, stop_event = None): waits.append(stop_event)

    monkeypatch.setattr(wait_random_module.random, "uniform", lambda minimum, maximum: 1.5)
    monkeypatch.setattr(wait_random_module, "_Wait", FakeWait)
    assert wait_random_module._WaitRandom(1, 2).execute(stop_event) is None
    assert durations == [1.5]
    assert waits == [stop_event]

def test_abstract_timing_action_probe():
    class TimingActionProbe(timing_action_module._TimingAction):
        def execute(self): return super().execute()

    assert TimingActionProbe().execute() is None

def test_wait_stops_when_the_kill_switch_is_already_set():
    KILL_SWITCH_EVENT.set()
    try: _Wait(1).execute()
    finally: KILL_SWITCH_EVENT.clear()

def test_wait_stops_when_cancelled_by_an_external_event():
    stop_event = threading.Event()
    threading.Timer(0.05, stop_event.set).start()
    start_time = time.perf_counter()
    assert _Wait(5).execute(stop_event = stop_event) is None
    assert time.perf_counter() - start_time < 0.5

def test_wait_is_interrupted_promptly_by_the_kill_switch_instead_of_running_the_full_duration():
    threading.Timer(0.25, KILL_SWITCH_EVENT.set).start()
    start_time = time.perf_counter()
    Timing().wait(5)
    elapsed = time.perf_counter() - start_time
    KILL_SWITCH_EVENT.clear()
    assert elapsed < 1

def test_wait_rejects_negative_duration():
    with pytest.raises(ValueError, match = "Duration cannot be negative."): Timing().wait(-0.01)

def test_wait_until_returns_true_as_soon_as_the_condition_becomes_true():
    calls = {"count": 0}

    def becomes_true_on_the_third_check():
        calls["count"] += 1
        return calls["count"] >= 3

    result = _WaitUntil(becomes_true_on_the_third_check, timeout = 5, poll_interval = 0.01).execute()
    assert result is True
    assert calls["count"] == 3

def test_wait_until_applies_additional_wait_after_the_condition_is_met(monkeypatch):
    waits = []

    class FakeWait:
        def __init__(self, duration): self.duration = duration

        def execute(self, stop_event = None): waits.append((self.duration, stop_event))

    stop_event = threading.Event()
    monkeypatch.setattr(wait_until_module, "_Wait", FakeWait)
    result = _WaitUntil(lambda: True, additional_wait = 0.5).execute(stop_event = stop_event)
    assert result is True
    assert waits == [(0.5, stop_event)]
    waits.clear()

    class FakeClock:
        def __init__(self, values): self.values = iter(values)

        @property
        def time(self): return next(self.values)

    fake_clock = FakeClock((0, 0, 2))
    monkeypatch.setattr(
        wait_until_module, "_GetTime", lambda: SimpleNamespace(execute = lambda: fake_clock.time)
    )
    result = _WaitUntil(lambda: False, timeout = 1, additional_wait = 0.5, poll_interval = 0.1).execute()
    assert result is False
    assert waits == [(0.1, None)]
    with pytest.raises(ValueError, match = "Additional wait cannot be negative"):
        _WaitUntil(lambda: False, additional_wait = -1)

def test_wait_until_returns_false_after_timing_out():
    start_time = time.perf_counter()
    result = _WaitUntil(lambda: False, timeout = 0.3, poll_interval = 0.01).execute()
    elapsed = time.perf_counter() - start_time
    assert result is False
    assert 0.3 <= elapsed < 1

def test_wait_until_stops_early_when_its_stop_event_is_set():
    stop_event = threading.Event()
    threading.Timer(0.1, stop_event.set).start()
    start_time = time.perf_counter()
    result = _WaitUntil(
        lambda: False, timeout = None, poll_interval = 0.01
    ).execute(stop_event = stop_event)
    elapsed = time.perf_counter() - start_time
    assert result is False
    assert elapsed < 0.5

def test_measure_time_preserves_the_return_value_and_arguments():
    @measure_time
    def add(a, b): return a + b

    assert add(2, 3) == 5

def test_measure_time_does_not_swallow_exceptions():
    @measure_time
    def boom(): raise ValueError("Expected")

    with pytest.raises(ValueError, match = "Expected"): boom()