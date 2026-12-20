from ._keyboard_action import _KeyboardAction
from .._utilities import _validate_key, _apply_variation
from ..backend.windows.keyboard._keyboard_input import _send_key
from ..backend.windows.keyboard._key_repeat import _start_key_repeat
from ..timing import Timing

class _HoldKey(_KeyboardAction):
    def __init__(self, key, physics = None):
        super().__init__(physics = physics)
        _validate_key(key)
        self.key = key

    def execute(self):
        Timing().wait(_apply_variation(self.physics.press_delay, self.physics.press_delay_variation))
        _send_key(self.key, key_released = False)
        if self.physics.auto_repeat: _start_key_repeat(self.key)