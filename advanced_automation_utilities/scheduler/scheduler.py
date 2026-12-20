from ._once import _Once
from ._every import _Every
from ._pause import _Pause
from ._resume import _Resume
from ._wait import _Wait
from ._cancel import _Cancel
from ..task import Task
from ..types import IntervalMode
from types import TracebackType
from typing import Self, Optional, Callable, Any
import threading

class Scheduler:
    """
    **`Scheduler`:** Schedules and manages asynchronous one-off and repeating tasks.

    **Description:**

    Executes arbitrary functions on background threads, returning `Task` objects that support waiting, pausing, resuming, and cancellation. Supports individual task control via `Task` methods and bulk control across all active tasks managed by a `Scheduler` instance.
    """
    def __init__(self) -> None:
        """
        **Description:**

        Initializes the scheduler's task registry and synchronization lock.

        **Returns:**

        **`None`**
        """
        self._tasks = set()
        self._lock = threading.Lock()

    def __enter__(self) -> Self:
        """
        **Description:**

        Returns this scheduler instance for use in a `with` statement.

        **Returns:**

        **`Self`**
        """
        return self

    def __exit__(
        self,
        exception_type: Optional[type[BaseException]],
        exception_value: Optional[BaseException],
        exception_traceback: Optional[TracebackType]
    ) -> None:
        """
        **Description:**

        Cancels all active tasks and waits for their threads to finish when exiting a `with` statement.

        **Arguments:**

        - **`exception_type` (`Optional[type[BaseException]]`)**
        - **`exception_value` (`Optional[BaseException]`)**
        - **`exception_traceback` (`Optional[TracebackType]`)**

        **Returns:**

        **`None`**
        """
        self.cancel(wait = True)

    def once(self, callback: Callable[[], Any], delay: float = 0) -> Task:
        """
        **`Scheduler().once()`:** Schedules a function to run once asynchronously.

        **Description:**

        Runs the callback on a background thread immediately or after an optional delay in seconds, returning a `Task` to inspect its result, pause, resume, wait, or cancel.

        **Arguments:**

        - **`callback` (`Callable[[], Any]`)**
        - **`delay` (`float`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`Task`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.once(callback = lambda: Mouse().click(x = 250, y = 500), delay = 2.5)
        ```
        """
        return _Once(
            callback = callback, delay = delay, tasks = self._tasks, tasks_lock = self._lock
        ).execute()

    def every(
        self,
        interval: float,
        callback: Callable[[], Any],
        delay: float = 0,
        times: Optional[int] = None,
        interval_mode: IntervalMode = "after_completion"
    ) -> Task:
        """
        **`Scheduler().every()`:** Schedules a function to run repeatedly at a fixed interval.

        **Description:**

        Runs the callback repeatedly on a background thread until cancelled, stopped by the kill switch, or terminated by an unhandled exception. Set `times` to limit the total number of callback executions; the task completes after its final execution without waiting for another interval. Supports choosing whether `interval` starts counting when each execution begins (`"from_start"`) or after it finishes (`"after_completion"`).

        **Arguments:**

        - **`interval` (`float`):** Seconds. Must be > 0.
        - **`callback` (`Callable[[], Any]`)**
        - **`delay` (`float`):** Seconds. Must be ≥ 0.
        - **`times` (`Optional[int]`):** Must be > 0.
        - **`interval_mode` (`IntervalMode`):** Valid options: `"from_start"`, `"after_completion"`. Matching is case-insensitive.

        **Returns:**

        **`Task`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().click(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        ```
        """
        return _Every(
            interval = interval,
            callback = callback,
            delay = delay,
            times = times,
            interval_mode = interval_mode,
            tasks = self._tasks,
            tasks_lock = self._lock
        ).execute()

    def pause(self) -> None:
        """
        **`Scheduler().pause()`:** Pauses all active tasks managed by this scheduler.

        **Description:**

        Requests cooperative pausing for every active task scheduled by this `Scheduler` instance.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().click(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        scheduler.pause()
        ```
        """
        _Pause(tasks = self._tasks, tasks_lock = self._lock).execute()

    def resume(self) -> None:
        """
        **`Scheduler().resume()`:** Resumes all paused tasks managed by this scheduler.

        **Description:**

        Resumes every previously paused task scheduled by this `Scheduler` instance.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().click(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        scheduler.pause()
        Timing().wait(2.5)
        scheduler.resume()
        ```
        """
        _Resume(tasks = self._tasks, tasks_lock = self._lock).execute()

    def wait(self, timeout: Optional[float] = None) -> bool:
        """
        **`Scheduler().wait()`:** Waits for active tasks managed by this scheduler.

        **Description:**

        Waits for the tasks active when called; tasks scheduled afterwards are not included. The optional timeout applies to the entire wait, and the method returns False if it expires before all selected tasks finish. Once all selected tasks finish, the first task exception encountered is raised. When called from one of this scheduler's tasks, the calling task is excluded to avoid waiting for itself.

        **Arguments:**

        - **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        scheduler = Scheduler()
        scheduler.once(lambda: Mouse().move(x = 250, y = 500))
        scheduler.once(lambda: Keyboard().write(text = "Hello, world!", use_unicode = False))
        scheduler.wait(timeout = 5)
        ```
        """
        return _Wait(tasks = self._tasks, tasks_lock = self._lock, timeout = timeout).execute()

    def cancel(self, wait: bool = False, timeout: Optional[float] = None) -> None:
        """
        **`Scheduler().cancel()`:** Cancels all active tasks managed by this scheduler.

        **Description:**

        Requests cooperative cancellation for every active task created by this `Scheduler` instance, optionally waiting for their worker threads to finish. New tasks can still be scheduled afterwards.

        **Arguments:**

        - **`wait` (`bool`)**
        - **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().click(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        scheduler.cancel(wait = True, timeout = 5)
        ```
        """
        _Cancel(tasks = self._tasks, tasks_lock = self._lock, wait = wait, timeout = timeout).execute()