from ._run_until import _RunUntil
from ._scroll import _Scroll
from .._utilities import _validate_between_range, _validate_options
from ..task import _should_stop
import math

class _ScrollUntil(_RunUntil):
    def __init__(
        self,
        condition_function,
        amount = None,
        direction = "down",
        timeout = None,
        additional_wait = 0,
        poll_interval = 0.1,
        physics = None
    ):
        super().__init__(condition_function, timeout, additional_wait, poll_interval, physics)
        self.amount = amount
        self.direction = direction.lower()
        _validate_between_range(scroll_amount = self.amount)
        _validate_options(self.direction, ["up", "down", "left", "right"], "scroll direction")

    def _run_in_background(self, stop_event):
        remaining = math.inf if self.amount is None else self.amount
        while remaining > 0 and not _should_stop(stop_event):
            current_step = min(self.physics.scroll_step, remaining)
            _Scroll(current_step, self.direction, self.physics).execute(stop_event = stop_event)
            remaining -= current_step