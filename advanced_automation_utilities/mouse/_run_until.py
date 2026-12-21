from ._mouse_action import _MouseAction
from .._utilities import _validate_between_range, _validate_positive
from ..task import _get_active_time, _should_stop
from ..backend.windows.timing._waitable_timer import _WaitableEvent
from ..timing import Timing
from ..timing._wait import _Wait
from contextvars import copy_context
from abc import abstractmethod
import threading

class _RunUntil(_MouseAction):
    def __init__(
        self, condition_function, timeout = None, additional_wait = 0, poll_interval = 0.1, physics = None
    ):
        super().__init__(physics = physics)
        self.condition_function = condition_function
        self.timeout = timeout
        self.additional_wait = additional_wait
        self.poll_interval = poll_interval
        _validate_between_range(timeout = self.timeout, additional_wait = self.additional_wait)
        _validate_positive(poll_interval = self.poll_interval)

    def execute(self, stop_event = None):
        timing = Timing()
        background_stop_event = _WaitableEvent()
        active_context = copy_context()
        background_thread = threading.Thread(
            target = lambda: active_context.run(self._run_in_background, background_stop_event),
            daemon = True
        )
        background_thread.start()
        start_time = _get_active_time()
        is_condition_met = False
        try:
            while not _should_stop(stop_event):
                if self.timeout is not None and _get_active_time() - start_time >= self.timeout: break
                if self.condition_function():
                    is_condition_met = True
                    break
                if not background_thread.is_alive(): break
                timing.wait(self.poll_interval)
        finally:
            background_stop_event.set()
            background_thread.join()
        if is_condition_met: _Wait(self.additional_wait).execute(stop_event = stop_event)
        return is_condition_met

    @abstractmethod
    def _run_in_background(self, stop_event):
        pass