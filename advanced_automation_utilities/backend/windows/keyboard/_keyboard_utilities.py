from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import ctypes

_KEY_UP = 0x0002
_EXTENDED_KEY = 0x0001
_SCAN_CODE = 0x0008
_SHIFT_VIRTUAL_KEY = 0x10
_CONTROL_VIRTUAL_KEY = 0x11
_ALT_VIRTUAL_KEY = 0x12
_UNICODE = 0x0004
_KEY_PRESSED = 0x8000
_INJECTED = 0x10
_WINDOW_MESSAGE_KEY_DOWN = 0x0100
_WINDOW_MESSAGE_SYSTEM_KEY_DOWN = 0x0104
_WINDOW_MESSAGE_KEY_UP = 0x0101
_WINDOW_MESSAGE_SYSTEM_KEY_UP = 0x0105
_WINDOWS_HOOK_KEYBOARD_LOW_LEVEL = 13
_VIRTUAL_KEY_CODES = {
    "backspace":         0x08, "tab":               0x09, "clear":             0x0C,
    "enter":             0x0D, "shift":             0x10, "ctrl":              0x11,
    "alt":               0x12, "pause":             0x13, "caps_lock":         0x14,
    "esc":               0x1B, "space":             0x20, "page_up":           0x21,
    "page_down":         0x22, "end":               0x23, "home":              0x24,
    "left_arrow":        0x25, "up_arrow":          0x26, "right_arrow":       0x27,
    "down_arrow":        0x28, "select":            0x29, "print":             0x2A,
    "execute":           0x2B, "print_screen":      0x2C, "insert":            0x2D,
    "delete":            0x2E, "help":              0x2F, "0":                 0x30,
    "1":                 0x31, "2":                 0x32, "3":                 0x33,
    "4":                 0x34, "5":                 0x35, "6":                 0x36,
    "7":                 0x37, "8":                 0x38, "9":                 0x39,
    "a":                 0x41, "b":                 0x42, "c":                 0x43,
    "d":                 0x44, "e":                 0x45, "f":                 0x46,
    "g":                 0x47, "h":                 0x48, "i":                 0x49,
    "j":                 0x4A, "k":                 0x4B, "l":                 0x4C,
    "m":                 0x4D, "n":                 0x4E, "o":                 0x4F,
    "p":                 0x50, "q":                 0x51, "r":                 0x52,
    "s":                 0x53, "t":                 0x54, "u":                 0x55,
    "v":                 0x56, "w":                 0x57, "x":                 0x58,
    "y":                 0x59, "z":                 0x5A, "windows":           0x5B,
    "left_windows":      0x5B, "right_windows":     0x5C, "menu":              0x5D,
    "sleep":             0x5F, "numpad_0":          0x60, "numpad_1":          0x61,
    "numpad_2":          0x62, "numpad_3":          0x63, "numpad_4":          0x64,
    "numpad_5":          0x65, "numpad_6":          0x66, "numpad_7":          0x67,
    "numpad_8":          0x68, "numpad_9":          0x69, "multiply_key":      0x6A,
    "add_key":           0x6B, "separator_key":     0x6C, "subtract_key":      0x6D,
    "decimal_key":       0x6E, "numpad_decimal":    0x6E, "divide_key":        0x6F,
    "f1":                0x70, "f2":                0x71, "f3":                0x72,
    "f4":                0x73, "f5":                0x74, "f6":                0x75,
    "f7":                0x76, "f8":                0x77, "f9":                0x78,
    "f10":               0x79, "f11":               0x7A, "f12":               0x7B,
    "num_lock":          0x90, "scroll_lock":       0x91, "left_shift":        0xA0,
    "right_shift":       0xA1, "left_ctrl":         0xA2, "right_ctrl":        0xA3,
    "left_alt":          0xA4, "right_alt":         0xA5, "browser_back":      0xA6,
    "browser_forward":   0xA7, "browser_refresh":   0xA8, "browser_stop":      0xA9,
    "browser_search":    0xAA, "browser_favorites": 0xAB, "browser_home":      0xAC,
    "volume_mute":       0xAD, "volume_down":       0xAE, "volume_up":         0xAF,
    "media_next":        0xB0, "media_prev":        0xB1, "media_stop":        0xB2,
    "media_play_pause":  0xB3, "semicolon":         0xBA, "equals":            0xBB,
    "comma":             0xBC, "minus":             0xBD, "period":            0xBE,
    "slash":             0xBF, "backtick":          0xC0, "left_bracket":      0xDB,
    "backslash":         0xDC, "right_bracket":     0xDD, "apostrophe":        0xDE,
    "iso_backslash":     0xE2, "application":       0x5D, "numpad_enter":      0x0D,
    "numpad_equal":      0x92, "zoom":              0xFB
}

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_key_states = {}

if hasattr(_user32, "VkKeyScanW"):
    _user32.VkKeyScanW.argtypes = [ctypes.c_wchar]
    _user32.VkKeyScanW.restype = ctypes.c_short
if hasattr(_user32, "GetAsyncKeyState"):
    _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    _user32.GetAsyncKeyState.restype = ctypes.c_short

def _get_virtual_key_code(key):
    if isinstance(key, tuple): return key
    key_lower = key.lower()
    if key_lower in _VIRTUAL_KEY_CODES: return _VIRTUAL_KEY_CODES[key_lower], 0
    if len(key) == 1:
        if ord(key) > 0xFFFF: return None
        virtual_key = _user32.VkKeyScanW(key)
        if virtual_key == -1: return None
        return virtual_key & 0xFF, virtual_key >> 8
    return None

def _get_character_key_code(character):
    if ord(character) > 0xFFFF:
        return None
    virtual_key = _user32.VkKeyScanW(character)
    if virtual_key == -1: return None
    return virtual_key & 0xFF, virtual_key >> 8