from ._timing_action import _TimingAction
from ._time import _GetTime
from ._wait import _Wait
from .._utilities import _validate_between_range

class _WaitUntil(_TimingAction):
    def __init__(self, condition_function, timeout = 0, additional_wait = 0, poll_interval = 0.1):
        self.condition_function = condition_function
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.additional_wait = additional_wait
        _validate_between_range(
            timeout = self.timeout,
            poll_interval = self.poll_interval,
            additional_wait = self.additional_wait
        )

    def execute(self, stop_event = None):
        start_time = _GetTime().execute()
        while self.timeout == 0 or _GetTime().execute() - start_time < self.timeout:
            if stop_event is not None and stop_event.is_set(): break
            if self.condition_function():
                if self.additional_wait > 0: _Wait(self.additional_wait).execute(stop_event = stop_event)
                return True
            _Wait(self.poll_interval).execute(stop_event = stop_event)
        return False