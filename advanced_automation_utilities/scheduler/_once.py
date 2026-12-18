from ._scheduler_action import _SchedulerAction
from ..task import Task
from .._utilities import _validate_between_range

class _Once(_SchedulerAction):
    def __init__(self, callback, delay = 0, tasks = None, tasks_lock = None):
        super().__init__(tasks = tasks, tasks_lock = tasks_lock)
        if not callable(callback):
            raise TypeError("callback must be callable.")
        _validate_between_range(delay = delay)
        self.callback = callback
        self.delay = delay

    def execute(self):
        task = Task()
        task._function = self.callback
        return self._start_task(task, self._run, (task,), self.tasks, self.tasks_lock)

    def _run(self, task):
        try:
            if self.delay > 0 and not task._wait_with_pause(self.delay):
                return
            if not task._checkpoint():
                return
            self._execute_callback(task)
        except BaseException as error:
            task._exception = error
        finally: self._finish_task(task, self.tasks, self.tasks_lock)