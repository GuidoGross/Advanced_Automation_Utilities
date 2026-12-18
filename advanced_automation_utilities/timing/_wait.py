from ._timing_action import _TimingAction
from ..task import _ACTIVE_TASK
from .._kill_switch_event import KILL_SWITCH_EVENT
from ..backend.windows.timing._waitable_timer import _wait_for_duration
from .._utilities import _validate_between_range
import threading

class _Wait(_TimingAction):
    def __init__(self, duration):
        _validate_between_range(duration = duration)
        self.duration = duration

    def execute(self, stop_event = None):
        task = _ACTIVE_TASK.get()
        if task is not None and (stop_event is None or isinstance(stop_event, threading.Event)):
            external_stop = None if stop_event is task._cancel_event else stop_event
            task._wait_with_pause(self.duration, stop_event = external_stop)
            return
        events = (KILL_SWITCH_EVENT,) if stop_event is None else (stop_event, KILL_SWITCH_EVENT)
        _wait_for_duration(self.duration, events)