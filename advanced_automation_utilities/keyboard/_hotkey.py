from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from .._utilities import _apply_variation
from ..task import _should_stop
from ..timing import Timing

class _Hotkey(_KeyboardAction):
    def __init__(self, *keys, physics = None):
        super().__init__(physics = physics)
        self.hold_keys = [_HoldKey(key, self.physics) for key in keys]
        self.release_keys = [_ReleaseKey(key, self.physics) for key in keys]

    def execute(self, stop_event = None):
        if _should_stop(stop_event): return
        timing = Timing()
        held_keys = 0
        try:
            for hold_key in self.hold_keys:
                if held_keys > 0:
                    timing.wait(
                        _apply_variation(self.physics.hotkey_delay, self.physics.hotkey_delay_variation)
                    )
                hold_key.execute()
                held_keys += 1
            timing.wait(
                _apply_variation(self.physics.press_duration, self.physics.press_duration_variation)
            )
        finally:
            for release_key in reversed(self.release_keys[:held_keys]): release_key.execute()