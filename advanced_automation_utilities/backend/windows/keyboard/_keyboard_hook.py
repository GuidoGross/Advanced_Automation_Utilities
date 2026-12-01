from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from . import _keyboard_utilities
from ...._kill_switch_event import trigger_kill_switch
from ctypes import wintypes
import threading
import ctypes

_blocked_keys = set()
_key_states = _keyboard_utilities._key_states
_hook_id = None
_hook_function = None
_hook_thread = None
_hook_ready_event = threading.Event()
_hook_error = 0
_kill_switch_enabled = False
_kill_switch_key = 0
_kill_switch_modifiers = []
_HookProcedure = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
_user32 = _keyboard_utilities._user32
_user32.SetWindowsHookExW.argtypes = [ctypes.c_int, _HookProcedure, wintypes.HINSTANCE, wintypes.DWORD]
_user32.SetWindowsHookExW.restype = wintypes.HHOOK
_user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
_user32.CallNextHookEx.restype = wintypes.LPARAM
_user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
_user32.UnhookWindowsHookEx.restype = wintypes.BOOL
_user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.PostThreadMessageW.restype = wintypes.BOOL

class _KeyboardHookStruct(ctypes.Structure):
    _fields_ = [
        ("virtual_key_code", wintypes.DWORD),
        ("scan_code", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("extra_information", ctypes.POINTER(ctypes.c_ulong))
    ]

def _is_pressed(key):
    virtual_key_result = _keyboard_utilities._get_virtual_key_code(key)
    if not virtual_key_result: return False
    virtual_key_code, _ = virtual_key_result
    if _key_states.get(virtual_key_code, False): return True
    return (_keyboard_utilities._user32.GetAsyncKeyState(virtual_key_code) & _keyboard_utilities._KEY_PRESSED) != 0

def _block_key(key):
    virtual_key_result = _keyboard_utilities._get_virtual_key_code(key)
    if virtual_key_result:
        virtual_key_code, _ = virtual_key_result
        _blocked_keys.add(virtual_key_code)
        _ensure_hook()

def _unblock_key(key):
    virtual_key_result = _keyboard_utilities._get_virtual_key_code(key)
    if virtual_key_result:
        virtual_key_code, _ = virtual_key_result
        if virtual_key_code in _blocked_keys: _blocked_keys.remove(virtual_key_code)
    _unhook_if_idle()

def _enable_kill_switch(keys):
    global _kill_switch_enabled, _kill_switch_key, _kill_switch_modifiers
    if not keys: return
    main_result = _keyboard_utilities._get_virtual_key_code(keys[-1])
    if not main_result: return
    main_key, _ = main_result
    modifiers = []
    for modifier in keys[:-1]:
        modifier_result = _keyboard_utilities._get_virtual_key_code(modifier)
        if modifier_result: modifiers.append(modifier_result[0])
    _kill_switch_key = main_key
    _kill_switch_modifiers = modifiers
    _kill_switch_enabled = True
    _ensure_hook()

def _disable_kill_switch():
    global _kill_switch_enabled
    _kill_switch_enabled = False
    _unhook_if_idle()

def _ensure_hook():
    global _hook_thread
    if _hook_thread is None or not _hook_thread.is_alive():
        _hook_ready_event.clear()
        _hook_thread = threading.Thread(target = _hook_worker, daemon = True)
        _hook_thread.start()
        _hook_ready_event.wait()
        if not _hook_id: raise OSError(_hook_error, "Failed to install low-level keyboard hook.")

def _hook_worker():
    global _hook_id, _hook_function, _hook_error
    user32 = _keyboard_utilities._user32

    def _low_level_keyboard_handler(hook_code, window_message, hook_data):
        if hook_code >= 0:
            hook_struct = ctypes.cast(hook_data, ctypes.POINTER(_KeyboardHookStruct)).contents
            virtual_key = hook_struct.virtual_key_code
            flags = hook_struct.flags
            is_injected = (flags & _keyboard_utilities._INJECTED) != 0
            if window_message in (_keyboard_utilities._WINDOW_MESSAGE_KEY_DOWN, _keyboard_utilities._WINDOW_MESSAGE_SYSTEM_KEY_DOWN):
                _key_states[virtual_key] = True
                if _kill_switch_enabled and virtual_key == _kill_switch_key:
                    all_modifiers_pressed = True
                    for modifier in _kill_switch_modifiers:
                        if not _key_states.get(modifier, False) and not (user32.GetAsyncKeyState(modifier) & _keyboard_utilities._KEY_PRESSED):
                            all_modifiers_pressed = False
                            break
                    if all_modifiers_pressed:
                        trigger_kill_switch()
                        return 1
            elif window_message in (_keyboard_utilities._WINDOW_MESSAGE_KEY_UP, _keyboard_utilities._WINDOW_MESSAGE_SYSTEM_KEY_UP):
                _key_states[virtual_key] = False
            if virtual_key in _blocked_keys and not is_injected: return 1
        return user32.CallNextHookEx(_hook_id, hook_code, window_message, hook_data)

    _hook_function = _HookProcedure(_low_level_keyboard_handler)
    _hook_id = user32.SetWindowsHookExW(
        _keyboard_utilities._WINDOWS_HOOK_KEYBOARD_LOW_LEVEL, _hook_function, None, 0
    )
    if not _hook_id: _hook_error = ctypes.get_last_error()
    _hook_ready_event.set()
    if not _hook_id: return
    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(message))
        user32.DispatchMessageW(ctypes.byref(message))

def _unhook_if_idle():
    global _hook_id, _hook_function, _hook_thread
    user32 = _keyboard_utilities._user32
    if not _blocked_keys and not _kill_switch_enabled and _hook_id:
        user32.UnhookWindowsHookEx(_hook_id)
        if _hook_thread and _hook_thread.is_alive():
            user32.PostThreadMessageW(_hook_thread.native_id, 0x0012, 0, 0)
            _hook_thread.join(timeout = 0.5)
            _hook_thread = None
        _hook_id = None
        _hook_function = None
        _key_states.clear()