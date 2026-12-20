from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from . import _keyboard_utilities
from ._keyboard_map import _KeyboardMap, _ANSI_MAP, _ISO_MAP
from ctypes import wintypes
import ctypes

_MAP_VIRTUAL_KEY_TO_SCAN_CODE = 0
_MAP_SCAN_CODE_TO_VIRTUAL_KEY = 1
_MAP_VIRTUAL_KEY_TO_EXTENDED_SCAN_CODE = 4
_EXTENDED_SCAN_CODES_BY_KEY = {
    "page_up": 0x49,
    "page_down": 0x51,
    "end": 0x4F,
    "home": 0x47,
    "left_arrow": 0x4B,
    "up_arrow": 0x48,
    "right_arrow": 0x4D,
    "down_arrow": 0x50,
    "insert": 0x52,
    "delete": 0x53,
    "print_screen": 0x37,
    "num_lock": 0x45,
    "numpad_enter": 0x1C
}

_keyboard_layout_maps = {}
_user32 = _keyboard_utilities._user32

_user32.GetForegroundWindow.argtypes = []
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD
_user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
_user32.GetKeyboardLayout.restype = wintypes.HKL
_user32.VkKeyScanExW.argtypes = [wintypes.WCHAR, wintypes.HKL]
_user32.VkKeyScanExW.restype = wintypes.SHORT
_user32.MapVirtualKeyExW.argtypes = [wintypes.UINT, wintypes.UINT, wintypes.HKL]
_user32.MapVirtualKeyExW.restype = wintypes.UINT
_user32.GetKeyState.argtypes = [ctypes.c_int]
_user32.GetKeyState.restype = ctypes.c_short
_user32.ToUnicodeEx.argtypes = [
    wintypes.UINT,
    wintypes.UINT,
    ctypes.POINTER(ctypes.c_ubyte),
    ctypes.POINTER(wintypes.WCHAR),
    ctypes.c_int,
    wintypes.UINT,
    wintypes.HKL
]
_user32.ToUnicodeEx.restype = ctypes.c_int

def _get_active_keyboard_layout():
    user32 = _keyboard_utilities._user32
    foreground_window = user32.GetForegroundWindow()
    thread_id = user32.GetWindowThreadProcessId(foreground_window, None) if foreground_window else 0
    return user32.GetKeyboardLayout(thread_id)

def _get_scan_code_by_virtual_key(virtual_key, layout, key_name = None):
    extended_scan_code = _EXTENDED_SCAN_CODES_BY_KEY.get(key_name.lower()) if key_name else None
    if extended_scan_code is not None: return extended_scan_code, True
    mapped_scan_code = _keyboard_utilities._user32.MapVirtualKeyExW(
        virtual_key, _MAP_VIRTUAL_KEY_TO_EXTENDED_SCAN_CODE, layout
    )
    if not mapped_scan_code: return None
    prefix = mapped_scan_code >> 8
    if prefix not in (0, 0xE0): return None
    return mapped_scan_code & 0xFF, prefix == 0xE0

def _unicode_character_for_key(scan_code, layout, shift):
    modifiers = _keyboard_utilities._SHIFT_MODIFIER if shift else 0
    return _unicode_character_for_key_with_modifiers(scan_code, layout, modifiers)

def _unicode_character_for_key_with_modifiers(scan_code, layout, modifiers):
    user32 = _keyboard_utilities._user32
    virtual_key = user32.MapVirtualKeyExW(scan_code, _MAP_SCAN_CODE_TO_VIRTUAL_KEY, layout)
    if not virtual_key: return None
    keyboard_state = (ctypes.c_ubyte * 256)()
    for modifier, modifier_virtual_key in _keyboard_utilities._MODIFIER_VIRTUAL_KEYS.items():
        if modifiers & modifier: keyboard_state[modifier_virtual_key] = 0x80
    buffer = ctypes.create_unicode_buffer(16)
    result = user32.ToUnicodeEx(virtual_key, scan_code, keyboard_state, buffer, len(buffer), 0, layout)
    if result <= 0: return None
    return buffer.value

def _get_key_by_virtual_key(virtual_key, layout):
    scan_code = _keyboard_utilities._user32.MapVirtualKeyExW(
        virtual_key, _MAP_VIRTUAL_KEY_TO_SCAN_CODE, layout
    )
    if not scan_code: return None
    return _get_keyboard_layout_map(layout)._get_key_by_scan_code(scan_code)

def _get_keyboard_layout_map(layout):
    if layout in _keyboard_layout_maps: return _keyboard_layout_maps[layout]
    iso_right_bracket = (
        _unicode_character_for_key(0x56, layout, False), _unicode_character_for_key(0x56, layout, True)
    )
    iso_backslash = (
        _unicode_character_for_key(0x2B, layout, False), _unicode_character_for_key(0x2B, layout, True)
    )
    base_map = _ISO_MAP if iso_right_bracket != iso_backslash else _ANSI_MAP
    layout_characters = {}
    for key in base_map.keys:
        normal_character = _unicode_character_for_key(key.scan_code, layout, False)
        shifted_character = _unicode_character_for_key(key.scan_code, layout, True)
        if normal_character is not None or shifted_character is not None:
            layout_characters[key.scan_code] = (normal_character, shifted_character)
    keyboard_map = _KeyboardMap(base_map.keys, layout_characters)
    _keyboard_layout_maps[layout] = keyboard_map
    return keyboard_map

def _get_character_action(character, layout = None):
    if len(character) != 1:
        raise TypeError("character must contain exactly one character")
    if ord(character) > 0xFFFF: return None
    if layout is None: layout = _get_active_keyboard_layout()
    virtual_key = _keyboard_utilities._user32.VkKeyScanExW(character, layout)
    if virtual_key == -1: return None
    modifiers = (virtual_key >> 8) & 0xFF
    if modifiers & 8: return None
    return virtual_key & 0xFF, modifiers

def _is_caps_lock_active():
    caps_lock_state = _keyboard_utilities._user32.GetKeyState(_keyboard_utilities._CAPS_LOCK_VIRTUAL_KEY)
    return (caps_lock_state & _keyboard_utilities._KEY_TOGGLED) != 0