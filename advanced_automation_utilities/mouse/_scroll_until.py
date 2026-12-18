from ._mouse_action import _MouseAction
from ._scroll import _Scroll
from ..task import _ACTIVE_TASK
from .._utilities import _validate_between_range, _validate_options
from ..timing import Timing
from ..timing._wait import _Wait
from contextvars import copy_context
import threading
import math

class _ScrollUntil(_MouseAction):
    def __init__(
        self,
        condition_function,
        amount = 0,
        direction = "down",
        timeout = None,
        additional_wait = 0,
        poll_interval = 0.1,
        physics = None
    ):
        super().__init__(physics = physics)
        self.condition_function = condition_function
        self.amount = amount
        self.direction = direction.lower()
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.additional_wait = additional_wait
        _validate_between_range(
            scroll_amount = self.amount,
            wait_time = self.timeout,
            poll_interval = self.poll_interval,
            additional_wait = self.additional_wait
        )
        _validate_options(self.direction, ["up", "down", "left", "right"], "scroll direction")

    def execute(self, stop_event = None):
        stop_scroll = False
        timing = Timing()
        task = _ACTIVE_TASK.get()
        initial_paused_duration = task._total_paused_seconds() if task is not None else 0
        active_context = copy_context()
        scrolled = 0
        limit = self.amount if self.amount > 0 else math.inf
        step = self.physics.scroll_step

        def scroller():
            nonlocal scrolled
            while not stop_scroll and scrolled < limit:
                if task is not None and not task._checkpoint(stop_event): break
                current_step = step if (limit - scrolled) >= step else int(limit - scrolled)
                _Scroll(
                    amount = current_step, direction = self.direction, physics = self.physics
                ).execute()
                scrolled += current_step

        scroll_thread = threading.Thread(target = lambda: active_context.run(scroller), daemon = True)
        scroll_thread.start()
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
                if not scroll_thread.is_alive(): break
                timing.wait(self.poll_interval)
        finally:
            stop_scroll = True
            scroll_thread.join()
        if is_condition_met and self.additional_wait > 0:
            _Wait(self.additional_wait).execute(stop_event = stop_event)
        return is_condition_met