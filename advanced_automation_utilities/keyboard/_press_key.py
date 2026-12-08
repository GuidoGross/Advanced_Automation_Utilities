from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from .._utilities import _apply_variation
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code
from ..timing import Timing

class _PressKey(_KeyboardAction):
    def __init__(self, key, physics = None):
        super().__init__(physics = physics)
        self.key = key
        if not _get_virtual_key_code(self.key):
            raise KeyError(f"The \"{self.key}\" key is not valid or supported.")

    def execute(self):
        try:
            _HoldKey(self.key, self.physics).execute()
            duration = self.physics.press_duration
            if self.physics.press_duration_variation > 0:
                duration = _apply_variation(duration, self.physics.press_duration_variation)
            Timing().wait(duration)
        finally: _ReleaseKey(self.key, self.physics).execute()