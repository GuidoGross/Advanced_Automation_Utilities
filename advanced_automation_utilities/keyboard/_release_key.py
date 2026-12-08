from ._keyboard_action import _KeyboardAction
from .._utilities import _apply_variation
from ..backend.windows.keyboard._keyboard_input import _send_key
from ..backend.windows.keyboard._key_repeat import _stop_key_repeat
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code
from ..timing import Timing

class _ReleaseKey(_KeyboardAction):
    def __init__(self, key, physics = None):
        super().__init__(physics = physics)
        self.key = key
        if not _get_virtual_key_code(self.key):
            raise KeyError(f"The \"{self.key}\" key is not valid or supported.")

    def execute(self):
        repeat_error = _stop_key_repeat(self.key)
        timing = Timing()
        delay = self.physics.press_delay
        if self.physics.press_delay_variation > 0:
            delay = _apply_variation(delay, self.physics.press_delay_variation)
        try: timing.wait(delay)
        finally: _send_key(self.key, key_released = True)
        if repeat_error is not None: raise repeat_error