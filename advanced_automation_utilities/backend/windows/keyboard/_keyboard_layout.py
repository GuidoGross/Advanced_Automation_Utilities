from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from . import _keyboard_utilities
from ._keyboard_map import _KeyboardMap, _ANSI_MAP, _ISO_MAP
from ctypes import wintypes
import ctypes

_MAP_VIRTUAL_KEY_TO_VSC_EX = 4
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

if hasattr(_user32, "GetForegroundWindow"):
    _user32.GetForegroundWindow.argtypes = []
    _user32.GetForegroundWindow.restype = wintypes.HWND
if hasattr(_user32, "GetWindowThreadProcessId"):
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
if hasattr(_user32, "GetKeyboardLayout"):
    _user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
    _user32.GetKeyboardLayout.restype = wintypes.HKL
if hasattr(_user32, "VkKeyScanExW"):
    _user32.VkKeyScanExW.argtypes = [wintypes.WCHAR, wintypes.HKL]
    _user32.VkKeyScanExW.restype = wintypes.SHORT
if hasattr(_user32, "MapVirtualKeyExW"):
    _user32.MapVirtualKeyExW.argtypes = [wintypes.UINT, wintypes.UINT, wintypes.HKL]
    _user32.MapVirtualKeyExW.restype = wintypes.UINT
if hasattr(_user32, "GetKeyState"):
    _user32.GetKeyState.argtypes = [ctypes.c_int]
    _user32.GetKeyState.restype = ctypes.c_short
if hasattr(_user32, "ToUnicodeEx"):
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
    get_foreground_window = getattr(_keyboard_utilities._user32, "GetForegroundWindow", None)
    get_window_thread_process_id = getattr(
        _keyboard_utilities._user32, "GetWindowThreadProcessId", None
    )
    get_keyboard_layout = getattr(_keyboard_utilities._user32, "GetKeyboardLayout", None)
    if get_foreground_window is None or get_keyboard_layout is None:
        return 0
    foreground_window = get_foreground_window()
    if not foreground_window or get_window_thread_process_id is None:
        return get_keyboard_layout(0)
    process_id = wintypes.DWORD()
    thread_id = get_window_thread_process_id(foreground_window, ctypes.byref(process_id))
    if not thread_id:
        return get_keyboard_layout(0)
    return get_keyboard_layout(thread_id)

def _get_scan_code_by_virtual_key(virtual_key, layout, key_name = None):
    extended_scan_code = _EXTENDED_SCAN_CODES_BY_KEY.get(key_name.lower()) if key_name else None
    if extended_scan_code is not None: return extended_scan_code, True
    map_virtual_key = getattr(_keyboard_utilities._user32, "MapVirtualKeyExW", None)
    if map_virtual_key is None: return None
    mapped_scan_code = map_virtual_key(virtual_key, _MAP_VIRTUAL_KEY_TO_VSC_EX, layout)
    if not mapped_scan_code: return None
    prefix = mapped_scan_code >> 8
    if prefix not in (0, 0xE0): return None
    return mapped_scan_code & 0xFF, prefix == 0xE0

def _unicode_character_for_key(scan_code, layout, shift):
    modifiers = 1 if shift else 0
    return _unicode_character_for_key_with_modifiers(scan_code, layout, modifiers)

def _unicode_character_for_key_with_modifiers(scan_code, layout, modifiers):
    user32 = _keyboard_utilities._user32
    map_virtual_key = getattr(user32, "MapVirtualKeyExW", None)
    to_unicode = getattr(user32, "ToUnicodeEx", None)
    if map_virtual_key is None or to_unicode is None: return None
    virtual_key = map_virtual_key(scan_code, 1, layout)
    if not virtual_key: return None
    keyboard_state = (ctypes.c_ubyte * 256)()
    for modifier, modifier_virtual_key in ((1, 0x10), (2, 0x11), (4, 0x12)):
        if modifiers & modifier: keyboard_state[modifier_virtual_key] = 0x80
    buffer = ctypes.create_unicode_buffer(16)
    result = to_unicode(
            virtual_key, scan_code, keyboard_state, buffer, len(buffer), 0, layout
    )
    if result <= 0: return None
    return buffer.value

def _get_key_by_virtual_key(virtual_key, layout):
    map_virtual_key = getattr(_keyboard_utilities._user32, "MapVirtualKeyExW", None)
    if map_virtual_key is None: return None
    scan_code = map_virtual_key(virtual_key, 0, layout)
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
    virtual_key_scan_extended = getattr(_keyboard_utilities._user32, "VkKeyScanExW", None)
    if virtual_key_scan_extended is not None:
        virtual_key = virtual_key_scan_extended(character, layout)
    else:
        virtual_key = _keyboard_utilities._user32.VkKeyScanW(character)
    if virtual_key == -1:
        return None
    modifiers = (virtual_key >> 8) & 0xFF
    if modifiers & 8:
        return None
    return virtual_key & 0xFF, modifiers

def _is_caps_lock_active():
    get_key_state = getattr(_keyboard_utilities._user32, "GetKeyState", None)
    if get_key_state is not None: return (get_key_state(0x14) & 1) != 0
    return bool(_keyboard_utilities._key_states.get(0x14, False))