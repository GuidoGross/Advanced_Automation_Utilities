from ._timing_action import _TimingAction
from .._utilities import _validate_between_range
from ..task import _ACTIVE_TASK
from .._kill_switch_event import _KILL_SWITCH_EVENT
from ..backend.windows.timing._waitable_timer import _wait_for_duration

class _Wait(_TimingAction):
    def __init__(self, duration):
        _validate_between_range(duration = duration)
        self.duration = duration

    def execute(self, stop_event = None):
        task = _ACTIVE_TASK.get()
        if task is not None: task._wait_with_pause(self.duration, stop_event = stop_event)
        else: _wait_for_duration(self.duration, (_KILL_SWITCH_EVENT, stop_event))