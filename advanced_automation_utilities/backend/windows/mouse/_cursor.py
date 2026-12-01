from .._windows_backend_utilities import _ensure_windows, _ensure_dpi_aware

_ensure_windows()

import ctypes

_user32 = ctypes.WinDLL("user32", use_last_error = True)

class _Point(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

def _get_cursor_position():
    _ensure_dpi_aware()
    point = _Point()
    _user32.GetCursorPos(ctypes.byref(point))
    return point.x, point.y

def _set_cursor_position(x, y):
    _ensure_dpi_aware()
    if not _user32.SetCursorPos(int(x), int(y)): raise ctypes.WinError(ctypes.get_last_error())