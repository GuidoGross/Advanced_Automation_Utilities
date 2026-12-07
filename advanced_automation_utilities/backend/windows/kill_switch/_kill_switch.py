from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ..keyboard import _keyboard_utilities, _keyboard_hook
from ...._kill_switch_event import trigger_kill_switch

_kill_switch_enabled = False
_kill_switch_key = 0
_kill_switch_modifiers = []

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
    _keyboard_hook._ensure_hook()

def _disable_kill_switch():
    global _kill_switch_enabled
    _kill_switch_enabled = False
    _keyboard_hook._unhook_if_idle()

def _is_enabled():
    return _kill_switch_enabled

def _handle_key_down(virtual_key, key_states, user32):
    if not _kill_switch_enabled or virtual_key != _kill_switch_key: return False
    for modifier in _kill_switch_modifiers:
        if not key_states.get(modifier, False) and not (user32.GetAsyncKeyState(modifier) & _keyboard_utilities._KEY_PRESSED):
            return False
    trigger_kill_switch()
    return True