from ._keyboard_action import _KeyboardAction
from .._utilities import _validate_key
from ..backend.windows.keyboard._keyboard_hook import _is_pressed as _read_pressed_state

class _IsPressed(_KeyboardAction):
    def __init__(self, key):
        _validate_key(key)
        self.key = key

    def execute(self): return _read_pressed_state(self.key)