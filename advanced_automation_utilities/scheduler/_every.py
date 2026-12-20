from ._scheduler_action import _SchedulerAction
from ..task import Task
from .._utilities import _validate_positive, _validate_between_range, _validate_options

class _Every(_SchedulerAction):
    def __init__(
        self,
        interval,
        callback,
        delay = 0,
        times = None,
        interval_mode = "after_completion",
        tasks = None,
        tasks_lock = None
    ):
        super().__init__(tasks = tasks, tasks_lock = tasks_lock)
        if not callable(callback):
            raise TypeError("callback must be callable.")
        _validate_positive(interval = interval)
        _validate_between_range(delay = delay)
        if times is not None and type(times) is not int:
            raise TypeError("Times must be an integer or None.")
        _validate_positive(times = times)
        normalized_mode = interval_mode.lower() if isinstance(interval_mode, str) else interval_mode
        _validate_options(normalized_mode, ["from_start", "after_completion"], "interval mode")
        self.interval = interval
        self.callback = callback
        self.delay = delay
        self.interval_mode = normalized_mode
        self.times = times

    def execute(self):
        task = Task()
        return self._start_task(task, self._run, (task,), self.tasks, self.tasks_lock)

    def _run(self, task):
        try:
            if self.delay > 0 and not task._wait_with_pause(self.delay):
                return
            completed_executions = 0
            while task._checkpoint():
                iteration_start = task._get_active_time()
                task._run_callback(self.callback)
                completed_executions += 1
                if not task._checkpoint(): break
                if self.times is not None and completed_executions >= self.times: break
                if self.interval_mode == "after_completion": wait_duration = self.interval
                else: wait_duration = self.interval - (task._get_active_time() - iteration_start)
                if wait_duration > 0 and not task._wait_with_pause(wait_duration): break
        except BaseException as error: task._fail(error)
        finally: self._finish_task(task, self.tasks, self.tasks_lock)