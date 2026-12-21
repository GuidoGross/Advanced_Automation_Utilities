from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from .._windows_input import _Input, _MouseInput, _MOUSE_INPUT_TYPE
import ctypes

_LEFT_BUTTON_DOWN = 0x0002
_LEFT_BUTTON_UP = 0x0004
_RIGHT_BUTTON_DOWN = 0x0008
_RIGHT_BUTTON_UP = 0x0010
_MIDDLE_BUTTON_DOWN = 0x0020
_MIDDLE_BUTTON_UP = 0x0040
_WHEEL = 0x0800
_HORIZONTAL_WHEEL = 0x1000
_MOUSE_DOWN_FLAGS = {
    "left": _LEFT_BUTTON_DOWN,
    "right": _RIGHT_BUTTON_DOWN,
    "middle": _MIDDLE_BUTTON_DOWN
}
_MOUSE_UP_FLAGS = {
    "left": _LEFT_BUTTON_UP,
    "right": _RIGHT_BUTTON_UP,
    "middle": _MIDDLE_BUTTON_UP
}
_SCROLL_FLAGS = {
    "up": (_WHEEL, 1),
    "down": (_WHEEL, -1),
    "right": (_HORIZONTAL_WHEEL, 1),
    "left": (_HORIZONTAL_WHEEL, -1)
}

_user32 = ctypes.WinDLL("user32", use_last_error = True)

def _send_mouse_input(flags, mouse_data = 0):
    input_item = _Input(
        type = _MOUSE_INPUT_TYPE, mouse_input = _MouseInput(mouse_data = mouse_data, flags = flags)
    )
    if _user32.SendInput(1, ctypes.byref(input_item), ctypes.sizeof(_Input)) == 0:
        raise ctypes.WinError(ctypes.get_last_error())

def _mouse_down(button):
    _send_mouse_input(_MOUSE_DOWN_FLAGS[button])

def _mouse_up(button):
    _send_mouse_input(_MOUSE_UP_FLAGS[button])

def _scroll(amount, direction):
    flag, sign = _SCROLL_FLAGS[direction]
    _send_mouse_input(flag, mouse_data = int(amount) * sign)