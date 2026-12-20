from ._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ctypes import wintypes
import ctypes

_MOUSE_INPUT_TYPE = 0
_KEYBOARD_INPUT_TYPE = 1

class _MouseInput(ctypes.Structure):
    _fields_ = (
        ("delta_x", wintypes.LONG),
        ("delta_y", wintypes.LONG),
        ("mouse_data", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_information", ctypes.POINTER(ctypes.c_ulong))
    )

class _KeyboardInput(ctypes.Structure):
    _fields_ = (
        ("virtual_key_code", wintypes.WORD),
        ("scan_code", wintypes.WORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_information", ctypes.POINTER(ctypes.c_ulong))
    )

class _Input(ctypes.Structure):
    class _InputUnion(ctypes.Union):
        _fields_ = (("mouse_input", _MouseInput), ("keyboard_input", _KeyboardInput))

    _anonymous_ = ("_input_union",)
    _fields_ = (("type", wintypes.DWORD), ("_input_union", _InputUnion))