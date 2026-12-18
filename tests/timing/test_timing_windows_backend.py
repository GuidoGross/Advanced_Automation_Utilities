from advanced_automation_utilities.backend.windows.timing._waitable_timer import (
    _WaitableEvent, _NativeWaitableTimer, _wait_for_duration
)
import advanced_automation_utilities.backend.windows.timing._waitable_timer as waitable_timer_backend
from types import SimpleNamespace
import threading
import time
import pytest

def test_waitable_event_interrupts_a_native_wait_when_set():
    event = _WaitableEvent()
    timer = threading.Timer(0.05, event.set)
    timer.start()
    start_time = time.perf_counter()
    assert _wait_for_duration(5, (event,)) is False
    elapsed = time.perf_counter() - start_time
    timer.join()
    assert elapsed < 0.5

def test_waitable_event_reset_clears_native_state():
    event = _WaitableEvent()
    event.set()
    event.clear()
    assert _wait_for_duration(0.01, (event,)) is True

def test_waitable_event_raises_when_windows_cannot_create_a_handle(monkeypatch):
    monkeypatch.setattr(
        waitable_timer_backend, "_kernel32", SimpleNamespace(CreateEventW = lambda *arguments: 0)
    )
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 5)
    with pytest.raises(OSError): _WaitableEvent()

def test_native_waitable_timer_falls_back_when_high_resolution_timers_are_unsupported(monkeypatch):
    kernel32 = SimpleNamespace(
        CreateWaitableTimerExW = lambda *arguments: 0,
        CreateWaitableTimerW = lambda *arguments: 123,
        CloseHandle = lambda handle: None
    )
    monkeypatch.setattr(waitable_timer_backend, "_kernel32", kernel32)
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 87)
    timer = _NativeWaitableTimer()
    assert timer.handle == 123

def test_native_waitable_timer_raises_for_other_high_resolution_timer_errors(monkeypatch):
    fallback_timer_calls = []
    kernel32 = SimpleNamespace(
        CreateWaitableTimerExW = lambda *arguments: 0,
        CreateWaitableTimerW = lambda *arguments: fallback_timer_calls.append(arguments),
        CloseHandle = lambda handle: None
    )
    monkeypatch.setattr(waitable_timer_backend, "_kernel32", kernel32)
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 5)
    with pytest.raises(OSError): _NativeWaitableTimer()
    assert fallback_timer_calls == []

def test_native_waitable_timer_raises_when_standard_timer_creation_fails(monkeypatch):
    kernel32 = SimpleNamespace(
        CreateWaitableTimerExW = lambda *arguments: 0,
        CreateWaitableTimerW = lambda *arguments: 0,
        CloseHandle = lambda handle: None
    )
    monkeypatch.setattr(waitable_timer_backend, "_kernel32", kernel32)
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 87)
    with pytest.raises(OSError): _NativeWaitableTimer()

def test_native_waitable_timer_raises_when_arming_fails(monkeypatch):
    monkeypatch.setattr(
        waitable_timer_backend, "_kernel32", SimpleNamespace(SetWaitableTimer = lambda *arguments: False)
    )
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 5)
    timer = object.__new__(_NativeWaitableTimer)
    timer.handle = 123
    with pytest.raises(OSError): timer.arm(0.1)

def test_wait_for_duration_supports_sub_millisecond_durations():
    assert _wait_for_duration(0.001, ()) is True

def test_wait_for_duration_does_not_busy_wait_during_short_intervals():
    start_time = time.thread_time()
    assert _wait_for_duration(0.1, ()) is True
    assert time.thread_time() - start_time < 0.05

def test_wait_for_duration_sleeps_when_waiting_without_handles(monkeypatch):
    class StopWaiting(Exception): pass

    sleep_calls = []

    def stop_after_second_sleep(duration):
        sleep_calls.append(duration)
        if len(sleep_calls) == 2: raise StopWaiting

    monkeypatch.setattr(waitable_timer_backend.time, "sleep", stop_after_second_sleep)
    with pytest.raises(StopWaiting): _wait_for_duration(None, ())
    assert len(sleep_calls) == 2

def test_wait_for_duration_raises_when_windows_wait_fails(monkeypatch):
    timer = SimpleNamespace(handle = 123, arm = lambda duration: None)
    kernel32 = SimpleNamespace(
        WaitForMultipleObjects = lambda *arguments: waitable_timer_backend._WAIT_FAILED
    )
    monkeypatch.setattr(waitable_timer_backend, "_get_waitable_timer", lambda: timer)
    monkeypatch.setattr(waitable_timer_backend, "_kernel32", kernel32)
    monkeypatch.setattr(waitable_timer_backend.ctypes, "get_last_error", lambda: 5)
    with pytest.raises(OSError): _wait_for_duration(0.1, ())