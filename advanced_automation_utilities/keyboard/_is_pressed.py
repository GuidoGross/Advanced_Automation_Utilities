from ._keyboard_action import _KeyboardAction
from ..backend.windows.keyboard._keyboard_hook import _is_pressed as _read_pressed_state
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code

class _IsPressed(_KeyboardAction):
    def __init__(self, key):
        self.key = key

    def execute(self):
        if not _get_virtual_key_code(self.key):
            raise KeyError(f"The \"{self.key}\" key is not valid or supported.")
        return _read_pressed_state(self.key)