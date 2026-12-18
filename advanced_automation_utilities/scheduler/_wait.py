from ._scheduler_action import _SchedulerAction
from .._utilities import _validate_between_range
import time
import threading

class _Wait(_SchedulerAction):
    def __init__(self, tasks, tasks_lock, timeout = None):
        super().__init__(tasks = tasks, tasks_lock = tasks_lock)
        if timeout is not None: _validate_between_range(timeout = timeout)
        self.timeout = timeout

    def execute(self):
        deadline = None if self.timeout is None else time.perf_counter() + self.timeout
        current_thread = threading.current_thread()
        tasks = [
            task for task in self._copy_tasks(self.tasks, self.tasks_lock)
            if task._thread is not current_thread
        ]
        for task in tasks:
            remaining = None if deadline is None else max(0, deadline - time.perf_counter())
            if not task._done_event.wait(timeout = remaining): return False
        for task in tasks: task.wait(timeout = 0)
        return True