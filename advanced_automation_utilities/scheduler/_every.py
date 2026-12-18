from ._scheduler_action import _SchedulerAction
from ..task import Task
from .._utilities import _validate_between_range, _validate_options
import time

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
        _validate_between_range(interval = interval, delay = delay)
        if interval <= 0:
            raise ValueError("Interval must be greater than 0.")
        if times is not None and type(times) is not int:
            raise TypeError("Times must be an integer or None.")
        if times is not None and times <= 0:
            raise ValueError("Times must be greater than 0.")
        normalized_mode = interval_mode.lower() if isinstance(interval_mode, str) else interval_mode
        _validate_options(normalized_mode, ["from_start", "after_completion"], "interval mode")
        self.interval = interval
        self.callback = callback
        self.delay = delay
        self.interval_mode = normalized_mode
        self.times = times

    def execute(self):
        task = Task()
        task._function = self.callback
        return self._start_task(task, self._run, (task,), self.tasks, self.tasks_lock)

    def _run(self, task):
        try:
            if self.delay > 0 and not task._wait_with_pause(self.delay):
                return
            completed_executions = 0
            while task._checkpoint():
                task._reset_paused_duration()
                iteration_start = time.perf_counter()
                self._execute_callback(task)
                completed_executions += 1
                paused_duration = task._consume_paused_duration()
                if not task._checkpoint(): break
                if self.times is not None and completed_executions >= self.times: break
                if self.interval_mode == "after_completion": wait_duration = self.interval
                else:
                    active_elapsed = max(0, (time.perf_counter() - iteration_start) - paused_duration)
                    wait_duration = max(0, self.interval - active_elapsed)
                if wait_duration > 0 and not task._wait_with_pause(wait_duration): break
        except BaseException as error:
            task._exception = error
        finally: self._finish_task(task, self.tasks, self.tasks_lock)