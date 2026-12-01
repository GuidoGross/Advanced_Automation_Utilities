from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from . import _keyboard_utilities
from ctypes import wintypes
import ctypes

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

class _HardwareInput(ctypes.Structure):
    _fields_ = (
        ("message", wintypes.DWORD),
        ("word_parameter_low", wintypes.WORD),
        ("word_parameter_high", wintypes.WORD)
    )

class _Input(ctypes.Structure):
    class _InputUnion(ctypes.Union):
        _fields_ = (
            ("mouse_input", _MouseInput),
            ("keyboard_input", _KeyboardInput),
            ("hardware_input", _HardwareInput)
        )

    _anonymous_ = ("_input_union",)
    _fields_ = (("type", wintypes.DWORD), ("_input_union", _InputUnion))

def _send_key(key, key_released = False):
    virtual_key_result = _keyboard_utilities._get_virtual_key_code(key)
    if not virtual_key_result: return
    virtual_key_code, modifiers = virtual_key_result
    inputs = []
    flags = _keyboard_utilities._KEY_UP if key_released else 0
    if key_released:
        inputs.append(
            _Input(
                type = 1,
                keyboard_input = _KeyboardInput(virtual_key_code = virtual_key_code, flags = flags)
            )
        )
    for bit, modifier_virtual_key in ((1, _keyboard_utilities._SHIFT_VIRTUAL_KEY), (2, _keyboard_utilities._CONTROL_VIRTUAL_KEY), (4, _keyboard_utilities._ALT_VIRTUAL_KEY)):
        if modifiers & bit:
            inputs.append(
                _Input(
                    type = 1,
                    keyboard_input = _KeyboardInput(
                        virtual_key_code = modifier_virtual_key, flags = flags
                    )
                )
            )
    if not key_released:
        inputs.append(
            _Input(
                type = 1,
                keyboard_input = _KeyboardInput(virtual_key_code = virtual_key_code, flags = flags)
            )
        )
    input_array_type = _Input * len(inputs)
    input_array = input_array_type(*inputs)
    user32 = _keyboard_utilities._user32
    if user32.SendInput(len(inputs), ctypes.byref(input_array), ctypes.sizeof(_Input)) != len(inputs):
        raise ctypes.WinError(ctypes.get_last_error())

def _send_virtual_key(virtual_key, key_released = False):
    input_down_up = _Input(
        type = 1,
        keyboard_input = _KeyboardInput(
            virtual_key_code = virtual_key, flags = _keyboard_utilities._KEY_UP if key_released else 0
        )
    )
    user32 = _keyboard_utilities._user32
    if user32.SendInput(1, ctypes.byref(input_down_up), ctypes.sizeof(input_down_up)) != 1:
        raise ctypes.WinError(ctypes.get_last_error())

def _send_unicode_input(text, key_released):
    flags = _keyboard_utilities._UNICODE | (_keyboard_utilities._KEY_UP if key_released else 0)
    user32 = _keyboard_utilities._user32
    for character in text:
        surrogate = character.encode("utf-16-le")
        for index in range(0, len(surrogate), 2):
            code = int.from_bytes(surrogate[index: index + 2], "little")
            unicode_input = _Input(
                type = 1,
                keyboard_input = _KeyboardInput(
                    virtual_key_code = 0, scan_code = code, flags = flags, time = 0
                )
            )
            if user32.SendInput(1, ctypes.byref(unicode_input), ctypes.sizeof(unicode_input)) != 1:
                raise ctypes.WinError(ctypes.get_last_error())

def _send_unicode_key_down(text):
    _send_unicode_input(text, key_released = False)

def _send_unicode_key_up(text):
    _send_unicode_input(text, key_released = True)