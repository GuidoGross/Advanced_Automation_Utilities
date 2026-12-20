from ._keyboard_action import _KeyboardAction
from .._utilities import _validate_key
from ..backend.windows.keyboard._keyboard_hook import _block_key

class _BlockKey(_KeyboardAction):
    def __init__(self, key):
        _validate_key(key)
        self.key = key

    def execute(self): _block_key(self.key)