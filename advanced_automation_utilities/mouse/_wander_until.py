from ._mouse_action import _MouseAction
from ._wander import _Wander
from ..task import _ACTIVE_TASK
from .._utilities import _validate_between_range, _validate_region
from ..timing import Timing
from ..timing._wait import _Wait
from contextvars import copy_context
import threading
import math

class _WanderUntil(_MouseAction):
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
        super().__init__(physics = physics)
        self.condition_function = condition_function
        self.region = region
        self.maximum_steps = maximum_steps
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.additional_wait = additional_wait
        _validate_region(self.region)
        _validate_between_range(
            timeout = self.timeout,
            poll_interval = self.poll_interval,
            additional_wait = self.additional_wait
        )
        if self.maximum_steps is not None: _validate_between_range(maximum_steps = self.maximum_steps)

    def execute(self, stop_event = None):
        inner_stop_event = threading.Event()
        timing = Timing()
        task = _ACTIVE_TASK.get()
        initial_paused_duration = task._total_paused_seconds() if task is not None else 0
        active_context = copy_context()

        def wanderer():
            wander_duration = math.inf if self.timeout is None else self.timeout
            _Wander(
                duration = wander_duration,
                region = self.region,
                maximum_steps = self.maximum_steps,
                physics = self.physics
            ).execute(stop_event = inner_stop_event)

        wander_thread = threading.Thread(target = lambda: active_context.run(wanderer), daemon = True)
        wander_thread.start()
        start_time = timing.time
        is_condition_met = False
        try:
            while True:
                if task is not None and not task._checkpoint(stop_event): break
                if stop_event is not None and stop_event.is_set(): break
                if self.timeout is not None:
                    paused_offset = (
                        task._total_paused_seconds() - initial_paused_duration
                    ) if task is not None else 0
                    if (timing.time - start_time) - paused_offset >= self.timeout: break
                if self.condition_function():
                    is_condition_met = True
                    break
                if not wander_thread.is_alive(): break
                timing.wait(self.poll_interval)
        finally:
            inner_stop_event.set()
            wander_thread.join()
        if is_condition_met and self.additional_wait > 0:
            _Wait(self.additional_wait).execute(stop_event = stop_event)
        return is_condition_met