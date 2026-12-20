from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from . import _keyboard_utilities
from ._keyboard_layout import _get_active_keyboard_layout, _get_scan_code_by_virtual_key
from .._windows_input import _Input, _KeyboardInput, _KEYBOARD_INPUT_TYPE
import threading
import ctypes

_pressed_key_layouts = {}
_pressed_key_layouts_lock = threading.RLock()

def _create_keyboard_input(virtual_key, flags, layout, key_name = None):
    scan_code_result = _get_scan_code_by_virtual_key(virtual_key, layout, key_name)
    if scan_code_result is None: return _KeyboardInput(virtual_key_code = virtual_key, flags = flags)
    scan_code, is_extended = scan_code_result
    scan_code_flags = flags | _keyboard_utilities._SCAN_CODE
    if is_extended: scan_code_flags |= _keyboard_utilities._EXTENDED_KEY
    return _KeyboardInput(scan_code = scan_code, flags = scan_code_flags)

def _send_key(key, key_released = False):
    virtual_key_code, modifiers = key_identity = _keyboard_utilities._get_virtual_key_code(key)
    flags = _keyboard_utilities._KEY_UP if key_released else 0
    with _pressed_key_layouts_lock:
        layout = _pressed_key_layouts.get(key_identity)
        if layout is None: layout = _get_active_keyboard_layout()
        keyboard_inputs = [
            _create_keyboard_input(modifier_virtual_key, flags, layout)
            for modifier, modifier_virtual_key in _keyboard_utilities._MODIFIER_VIRTUAL_KEYS.items()
            if modifiers & modifier
        ]
        main_input = _create_keyboard_input(
            virtual_key_code, flags, layout, key if isinstance(key, str) else None
        )
        keyboard_inputs.insert(0 if key_released else len(keyboard_inputs), main_input)
        inputs = [
            _Input(type = _KEYBOARD_INPUT_TYPE, keyboard_input = keyboard_input)
            for keyboard_input in keyboard_inputs
        ]
        input_array = (_Input * len(inputs))(*inputs)
        user32 = _keyboard_utilities._user32
        if user32.SendInput(len(inputs), ctypes.byref(input_array), ctypes.sizeof(_Input)) != len(inputs):
            raise ctypes.WinError(ctypes.get_last_error())
        if key_released: _pressed_key_layouts.pop(key_identity, None)
        else: _pressed_key_layouts.setdefault(key_identity, layout)

def _send_unicode_input(text, key_released):
    flags = _keyboard_utilities._UNICODE | (_keyboard_utilities._KEY_UP if key_released else 0)
    user32 = _keyboard_utilities._user32
    for character in text:
        surrogate = character.encode("utf-16-le")
        for index in range(0, len(surrogate), 2):
            code = int.from_bytes(surrogate[index: index + 2], "little")
            unicode_input = _Input(
                type = _KEYBOARD_INPUT_TYPE,
                keyboard_input = _KeyboardInput(
                    virtual_key_code = 0, scan_code = code, flags = flags, time = 0
                )
            )
            if user32.SendInput(1, ctypes.byref(unicode_input), ctypes.sizeof(unicode_input)) != 1:
                raise ctypes.WinError(ctypes.get_last_error())

def _send_unicode_key_down(text):
    _send_unicode_input(text, key_released = False)

def _send_unicode_key_up(text): _send_unicode_input(text, key_released = True)