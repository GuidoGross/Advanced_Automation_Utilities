from ._scheduler_action import _SchedulerAction
from .._utilities import _validate_between_range
import threading
import time

class _Cancel(_SchedulerAction):
    def __init__(self, tasks, tasks_lock, wait = False, timeout = None):
        super().__init__(tasks = tasks, tasks_lock = tasks_lock)
        if timeout is not None: _validate_between_range(timeout = timeout)
        self.wait = wait
        self.timeout = timeout

    def execute(self):
        tasks = self._copy_tasks(self.tasks, self.tasks_lock)
        for task in tasks: task.cancel()
        if not self.wait: return
        current_thread = threading.current_thread()
        deadline = None if self.timeout is None else time.perf_counter() + self.timeout
        for task in tasks:
            thread = task._thread
            if thread is None or thread is current_thread or not thread.is_alive(): continue
            remaining = None if deadline is None else max(0, deadline - time.perf_counter())
            thread.join(timeout = remaining)