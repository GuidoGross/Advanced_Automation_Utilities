from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ..keyboard import _keyboard_utilities, _keyboard_hook
from ...._kill_switch_event import _trigger_kill_switch

_kill_switch_enabled = False
_kill_switch_keys = ()
_kill_switch_modifiers = []

def _enable_kill_switch(keys):
    global _kill_switch_enabled, _kill_switch_keys, _kill_switch_modifiers
    *modifiers, main_keys = [_keyboard_utilities._get_physical_virtual_key_codes(key) for key in keys]
    _kill_switch_keys = main_keys
    _kill_switch_modifiers = modifiers
    _kill_switch_enabled = True
    _keyboard_hook._ensure_hook()

def _disable_kill_switch():
    global _kill_switch_enabled
    _kill_switch_enabled = False
    _keyboard_hook._unhook_if_idle()

def _is_enabled():
    return _kill_switch_enabled

def _handle_key_down(virtual_key):
    if not _kill_switch_enabled or virtual_key not in _kill_switch_keys: return False
    for modifier_keys in _kill_switch_modifiers:
        if not any(map(_keyboard_hook._is_virtual_key_pressed, modifier_keys)): return False
    _trigger_kill_switch()
    return True