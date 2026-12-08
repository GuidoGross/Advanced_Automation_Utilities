from ._keyboard_input import _send_key
from ._keyboard_utilities import _get_virtual_key_code
import threading

_REPEAT_DELAY = 0.5
_REPEAT_INTERVAL = 0.033
_NON_REPEATING_VIRTUAL_KEYS = {
    0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0x5D, 0x5F, 0x90, 0x91, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5
}
_active_key_repeats = {}
_active_key_repeats_lock = threading.Lock()

def _repeat_key(key, key_identity, state):
    stop_event = state["stop_event"]
    if stop_event.wait(_REPEAT_DELAY): return
    while not stop_event.wait(_REPEAT_INTERVAL):
        with _active_key_repeats_lock:
            if _active_key_repeats.get(key_identity) is not state:
                return
            try: _send_key(key, key_released = False)
            except OSError as error:
                state["error"] = error
                stop_event.set()
                return

def _start_key_repeat(key):
    virtual_key_result = _get_virtual_key_code(key)
    if virtual_key_result is None: return
    virtual_key, modifiers = virtual_key_result
    if virtual_key in _NON_REPEATING_VIRTUAL_KEYS: return
    key_identity = virtual_key, modifiers
    with _active_key_repeats_lock:
        if key_identity in _active_key_repeats:
            return
        state = {"stop_event": threading.Event(), "error": None}
        repeat_thread = threading.Thread(
            target = _repeat_key, args = (key, key_identity, state), daemon = True
        )
        state["thread"] = repeat_thread
        _active_key_repeats[key_identity] = state
        repeat_thread.start()

def _stop_key_repeat(key):
    virtual_key_result = _get_virtual_key_code(key)
    if virtual_key_result is None: return
    virtual_key, modifiers = virtual_key_result
    key_identity = virtual_key, modifiers
    with _active_key_repeats_lock:
        state = _active_key_repeats.pop(key_identity, None)
        if state is not None: state["stop_event"].set()
    if state is None: return None
    state["thread"].join()
    return state["error"]