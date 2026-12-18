from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from ..task import _ACTIVE_TASK
from .._kill_switch_event import KILL_SWITCH_EVENT
from .._utilities import _apply_variation
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code
from ..timing import Timing

class _Hotkey(_KeyboardAction):
    def __init__(self, *keys, physics = None):
        super().__init__(physics = physics)
        self.keys = keys
        for key in self.keys:
            if not _get_virtual_key_code(key):
                raise KeyError(f"The \"{key}\" key is not valid or supported.")

    def execute(self, stop_event = None):
        timing = Timing()
        task = _ACTIVE_TASK.get()
        if (task is not None and not task._checkpoint(stop_event)) or (stop_event is not None and stop_event.is_set()) or KILL_SWITCH_EVENT.is_set():
            return
        keys_held = []
        try:
            for i, key in enumerate(self.keys):
                _HoldKey(key, self.physics).execute()
                keys_held.append(key)
                if i < len(self.keys) - 1:
                    delay = self.physics.hotkey_delay
                    if self.physics.hotkey_delay_variation > 0:
                        delay = _apply_variation(delay, self.physics.hotkey_delay_variation)
                    timing.wait(delay)
            duration = self.physics.press_duration
            if self.physics.press_duration_variation > 0:
                duration = _apply_variation(duration, self.physics.press_duration_variation)
            timing.wait(duration)
        finally:
            for key in reversed(keys_held): _ReleaseKey(key, self.physics).execute()