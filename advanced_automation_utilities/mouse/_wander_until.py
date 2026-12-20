from ._run_until import _RunUntil
from ._wander import _Wander
from .._utilities import _validate_between_range, _validate_region
import math

class _WanderUntil(_RunUntil):
    def __init__(
        self,
        condition_function,
        region = None,
        maximum_steps = None,
        timeout = None,
        additional_wait = 0,
        poll_interval = 0.1,
        physics = None
    ):
        super().__init__(condition_function, timeout, additional_wait, poll_interval, physics)
        self.region = region
        self.maximum_steps = maximum_steps
        _validate_region(self.region)
        _validate_between_range(maximum_steps = self.maximum_steps)

    def _run_in_background(self, stop_event):
        duration = math.inf if self.timeout is None else self.timeout
        _Wander(duration, self.region, self.maximum_steps, self.physics).execute(stop_event = stop_event)