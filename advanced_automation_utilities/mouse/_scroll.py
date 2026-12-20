from ._mouse_action import _MouseAction
from .._utilities import (
    _validate_between_range, _validate_options, _apply_variation, _MINIMUM_POSITIVE_VALUE
)
from ..backend.windows.mouse._mouse_input import _scroll
from ..task import _should_stop
from ..timing import Timing

class _Scroll(_MouseAction):
    def __init__(self, amount, direction = "down", physics = None):
        super().__init__(physics = physics)
        self.amount = amount
        self.direction = direction.lower()
        _validate_between_range(scroll_amount = self.amount)
        _validate_options(self.direction, ["up", "down", "left", "right"], "scroll direction")

    def execute(self, stop_event = None):
        if self.amount == 0: return
        if self.physics.scroll_speed == 0 and self.physics.scroll_duration == 0:
            _scroll(self.amount, self.direction)
            return
        timing = Timing()
        base_pause = self._calculate_base_pause()
        remaining = self.amount
        while remaining > 0:
            if _should_stop(stop_event): return
            current_step = min(self.physics.scroll_step, remaining)
            _scroll(current_step, self.direction)
            timing.wait(_apply_variation(base_pause, self.physics.scroll_pause_variation))
            remaining -= current_step

    def _calculate_base_pause(self):
        if self.physics.scroll_duration > 0:
            duration = _apply_variation(
                self.physics.scroll_duration, self.physics.scroll_duration_variation
            )
            return max(_MINIMUM_POSITIVE_VALUE, duration) * self.physics.scroll_step / self.amount
        speed = _apply_variation(self.physics.scroll_speed, self.physics.scroll_speed_variation)
        return self.physics.scroll_step / max(_MINIMUM_POSITIVE_VALUE, speed)