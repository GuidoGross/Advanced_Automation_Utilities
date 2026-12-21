from ._keyboard_action import _KeyboardAction
from .._utilities import _validate_key
from ..backend.windows.keyboard._keyboard_hook import _is_pressed

class _IsPressed(_KeyboardAction):
    def __init__(self, *keys):
        if not keys:
            raise ValueError("At least one key is required.")
        for key in keys: _validate_key(key)
        self.keys = keys

    def execute(self): return all(map(_is_pressed, self.keys))