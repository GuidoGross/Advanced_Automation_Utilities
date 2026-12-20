from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import ctypes
lazy import subprocess

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_powrprof = ctypes.WinDLL("powrprof", use_last_error = True)

def _lock_screen():
    if not _user32.LockWorkStation(): raise ctypes.WinError(ctypes.get_last_error())

def _sign_out():
    _run_shutdown_command("/l")

def _sleep():
    if not _powrprof.SetSuspendState(False, True, False): raise ctypes.WinError(ctypes.get_last_error())

def _hibernate():
    _run_shutdown_command("/h")

def _shutdown(delay = 0):
    _run_shutdown_command("/s", "/t", str(delay))

def _restart(delay = 0):
    _run_shutdown_command("/r", "/t", str(delay))

def _run_shutdown_command(*arguments):
    result = subprocess.run(
        ["shutdown", *arguments],
        creationflags = subprocess.CREATE_NO_WINDOW,
        capture_output = True,
        encoding = "oem"
    )
    if result.returncode: raise OSError(f"Windows rejected the power request. {result.stderr.strip()}")