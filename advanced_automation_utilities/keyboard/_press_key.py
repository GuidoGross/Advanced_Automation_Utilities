from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from .._utilities import _apply_variation
from ..timing import Timing

class _PressKey(_KeyboardAction):
    def __init__(self, key, physics = None):
        super().__init__(physics = physics)
        self.key = key
        self.hold_key = _HoldKey(key, self.physics)
        self.release_key = _ReleaseKey(key, self.physics)

    def execute(self):
        try:
            self.hold_key.execute()
            Timing().wait(
                _apply_variation(self.physics.press_duration, self.physics.press_duration_variation)
            )
        finally: self.release_key.execute()