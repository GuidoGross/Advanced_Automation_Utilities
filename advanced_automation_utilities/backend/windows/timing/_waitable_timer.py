from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from threading import Event, local
from ctypes import wintypes
from math import ceil, isfinite
import ctypes
import weakref
import time

_CREATE_HIGH_RESOLUTION_WAITABLE_TIMER = 0x2
_TIMER_ALL_ACCESS = 0x1F0003
_FALLBACK_TIMER_ERRORS = {1, 50, 87}
_TICKS_PER_SECOND = 10_000_000
_FIRST_OBJECT_SIGNALED = 0
_WAIT_FAILED = 0xFFFFFFFF
_INFINITE_WAIT = 0xFFFFFFFF
_FALLBACK_POLL_INTERVAL = 0.01
_WAITABLE_TIMER_LOCAL = local()

_kernel32 = ctypes.WinDLL("kernel32", use_last_error = True)
_kernel32.CreateEventW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.CreateEventW.restype = wintypes.HANDLE
_kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
_kernel32.SetEvent.restype = wintypes.BOOL
_kernel32.ResetEvent.argtypes = (wintypes.HANDLE,)
_kernel32.ResetEvent.restype = wintypes.BOOL
_kernel32.CreateWaitableTimerExW.argtypes = (
    wintypes.LPVOID, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD
)
_kernel32.CreateWaitableTimerExW.restype = wintypes.HANDLE
_kernel32.CreateWaitableTimerW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
_kernel32.CreateWaitableTimerW.restype = wintypes.HANDLE
_kernel32.SetWaitableTimer.argtypes = (
    wintypes.HANDLE,
    ctypes.POINTER(ctypes.c_longlong),
    wintypes.LONG,
    wintypes.LPVOID,
    wintypes.LPVOID,
    wintypes.BOOL
)
_kernel32.SetWaitableTimer.restype = wintypes.BOOL
_kernel32.WaitForMultipleObjects.argtypes = (
    wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE), wintypes.BOOL, wintypes.DWORD
)
_kernel32.WaitForMultipleObjects.restype = wintypes.DWORD
_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
_kernel32.CloseHandle.restype = wintypes.BOOL

class _WaitableEvent(Event):
    def __init__(self):
        super().__init__()
        handle = _kernel32.CreateEventW(None, True, False, None)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self._native_handle = handle
        weakref.finalize(self, _kernel32.CloseHandle, handle)

    def set(self):
        super().set()
        if not _kernel32.SetEvent(self._native_handle): raise ctypes.WinError(ctypes.get_last_error())

    def clear(self):
        super().clear()
        if not _kernel32.ResetEvent(self._native_handle): raise ctypes.WinError(ctypes.get_last_error())

class _NativeWaitableTimer:
    def __init__(self):
        self.handle = _kernel32.CreateWaitableTimerExW(
            None, None, _CREATE_HIGH_RESOLUTION_WAITABLE_TIMER, _TIMER_ALL_ACCESS
        )
        if not self.handle:
            error = ctypes.get_last_error()
            if error not in _FALLBACK_TIMER_ERRORS:
                raise ctypes.WinError(error)
            self.handle = _kernel32.CreateWaitableTimerW(None, False, None)
            if not self.handle:
                raise ctypes.WinError(ctypes.get_last_error())
        weakref.finalize(self, _kernel32.CloseHandle, self.handle)

    def arm(self, duration):
        due_time = ctypes.c_longlong(-max(1, ceil(duration * _TICKS_PER_SECOND)))
        if not _kernel32.SetWaitableTimer(self.handle, ctypes.byref(due_time), 0, None, None, False):
            raise ctypes.WinError(ctypes.get_last_error())

def _get_waitable_timer():
    timer = getattr(_WAITABLE_TIMER_LOCAL, "timer", None)
    if timer is None: timer = _WAITABLE_TIMER_LOCAL.timer = _NativeWaitableTimer()
    return timer

def _wait_for_duration(duration, events):
    events = tuple(event for event in events if event is not None)
    if any(event.is_set() for event in events): return False
    if duration is not None and duration <= 0: return True
    has_unmanaged_events = any(getattr(event, "_native_handle", None) is None for event in events)
    deadline = None if duration is None or not isfinite(duration) else time.perf_counter() + duration
    while True:
        if any(event.is_set() for event in events): return False
        remaining = None if deadline is None else deadline - time.perf_counter()
        if remaining is not None and remaining <= 0: return True
        timer = None
        if remaining is not None or has_unmanaged_events:
            timer = _get_waitable_timer()
            timer_duration = _FALLBACK_POLL_INTERVAL if remaining is None else remaining
            if has_unmanaged_events: timer_duration = min(timer_duration, _FALLBACK_POLL_INTERVAL)
            timer.arm(timer_duration)
        handles = []
        if timer is not None: handles.append(timer.handle)
        handles.extend(
            event._native_handle for event in events if getattr(event, "_native_handle", None) is not None
        )
        if not handles:
            time.sleep(_FALLBACK_POLL_INTERVAL)
            continue
        handle_array = (wintypes.HANDLE * len(handles))(*handles)
        wait_result = _kernel32.WaitForMultipleObjects(len(handles), handle_array, False, _INFINITE_WAIT)
        if wait_result == _WAIT_FAILED:
            raise ctypes.WinError(ctypes.get_last_error())
        if timer is None or wait_result != _FIRST_OBJECT_SIGNALED: return False
        if not has_unmanaged_events and remaining is not None: return True