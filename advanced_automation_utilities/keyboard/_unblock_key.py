from ._keyboard_action import _KeyboardAction
from .._utilities import _validate_key
from ..backend.windows.keyboard._keyboard_hook import _unblock_key

class _UnblockKey(_KeyboardAction):
    def __init__(self, key):
        _validate_key(key)
        self.key = key

    def execute(self): _unblock_key(self.key)