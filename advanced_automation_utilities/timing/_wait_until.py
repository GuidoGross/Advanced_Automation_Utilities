from ._timing_action import _TimingAction
from ._wait import _Wait
from .._utilities import _validate_between_range, _validate_positive
from ..task import _get_active_time, _should_stop

class _WaitUntil(_TimingAction):
    def __init__(self, condition_function, timeout = None, additional_wait = 0, poll_interval = 0.1):
        self.condition_function = condition_function
        self.timeout = timeout
        self.additional_wait = additional_wait
        self.poll_interval = poll_interval
        _validate_between_range(timeout = self.timeout, additional_wait = self.additional_wait)
        _validate_positive(poll_interval = self.poll_interval)

    def execute(self, stop_event = None):
        start_time = _get_active_time()
        while not _should_stop(stop_event):
            if self.timeout is not None and _get_active_time() - start_time >= self.timeout: break
            if self.condition_function():
                _Wait(self.additional_wait).execute(stop_event = stop_event)
                return True
            _Wait(self.poll_interval).execute(stop_event = stop_event)
        return False