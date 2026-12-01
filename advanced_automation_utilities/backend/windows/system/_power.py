from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import ctypes
lazy import subprocess

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_powrprof = ctypes.WinDLL("powrprof", use_last_error = True)

def _lock_screen():
    _user32.LockWorkStation()

def _sign_out():
    subprocess.run(["shutdown", "/l"], creationflags = subprocess.CREATE_NO_WINDOW)

def _sleep():
    _powrprof.SetSuspendState(False, True, False)

def _hibernate():
    subprocess.run(["shutdown", "/h"], creationflags = subprocess.CREATE_NO_WINDOW)

def _shutdown(delay = 0):
    subprocess.run(["shutdown", "/s", "/t", str(delay)], creationflags = subprocess.CREATE_NO_WINDOW)

def _restart(delay = 0):
    subprocess.run(["shutdown", "/r", "/t", str(delay)], creationflags = subprocess.CREATE_NO_WINDOW)