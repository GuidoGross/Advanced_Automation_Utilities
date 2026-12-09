from ._task import Task
from .timing._wait import _Wait
from .timing._wait_random import _WaitRandom
from .timing._wait_until import _WaitUntil
from ._kill_switch_event import KILL_SWITCH_EVENT
from .exceptions import KillSwitchTriggered
from contextvars import ContextVar
from typing import Optional, Any, Callable, Self
from types import TracebackType
import queue
import threading
import inspect

_ACTIVE_WORKER_TASK = ContextVar("_ACTIVE_WORKER_TASK", default = None)

class _QueueableController:
    """
    **`_QueueableController`:** Provides shared queued execution for controllers.

    **Description:**

    Manages task queues, background workers, execution synchronization, and context-manager cleanup.
    """
    def __init__(self) -> None:
        """
        **Description:**

        Initializes the controller's task queue, worker state, and execution locks.

        **Returns:**

        **`None`**
        """
        self._task_queue: queue.Queue[Optional[Task]] = queue.Queue()
        self._worker_thread: Optional[threading.Thread] = None
        self._worker_lock = threading.Lock()
        self._execution_lock = threading.RLock()
        self.results: list[Any] = []
        self.last_result: Any = None

    def __enter__(self) -> Self:
        """
        **Description:**

        Returns this controller instance for use in a `with` statement.

        **Returns:**

        **`Self`**
        """
        return self

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType]
    ) -> None:
        """
        **Description:**

        Closes the controller's worker when the `with` statement exits without suppressing exceptions.

        **Arguments:**

        - **`exc_type` (`Optional[type[BaseException]]`)**
        - **`exc_val` (`Optional[BaseException]`)**
        - **`exc_tb` (`Optional[TracebackType]`)**

        **Returns:**

        **`None`**
        """
        self._close()

    def asynchronous(self, function: Callable[[], Any]) -> Task:
        """
        **`asynchronous()`:** Runs a function asynchronously.

        **Description:**

        Runs the complete function on a background worker and returns a Task that can be awaited or cancelled. Functions submitted to the same controller execute sequentially in FIFO order.

        **Arguments:**

        - **`function` (`Callable[[], Any]`)**

        **Returns:**

        **`Task`**

        **Example:**

        ```python
        def move_mouse(): mouse.move(x = 250, y = 500).click(x = 250, y = 500, button = "left", clicks = 1)

        mouse_task = mouse.asynchronous(move_mouse)
        ```
        """
        if not callable(function):
            raise TypeError("function must be callable.")
        task = Task()
        task._function = function
        self._submit_task(task)
        return task

    def wait(self, duration: float) -> Self:
        """
        **`wait()`:** Pauses execution for an exact duration.

        **Description:**

        Pauses the current execution for the specified number of seconds. Inside an asynchronous function, it pauses that controller's worker in sequence with the other operations.

        **Arguments:**

        - **`duration` (`float`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        mouse_task = mouse.asynchronous(lambda: mouse.wait(duration = 2.5))
        ```
        """
        return self._execute_or_queue(_Wait(duration = duration))

    def wait_random(self, minimum_duration: float, maximum_duration: float) -> Self:
        """
        **`wait_random()`:** Pauses execution for a random duration within two limits.

        **Description:**

        Chooses a random duration between the specified limits and pauses execution for that amount of time. Inside an asynchronous function it pauses the controller's worker in sequence with the rest of the function.

        **Arguments:**

        - **`minimum_duration` (`float`):** Seconds. Must be ≥ 0.
        - **`maximum_duration` (`float`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        mouse_task = mouse.asynchronous(
            lambda: mouse.wait_random(minimum_duration = 1, maximum_duration = 3)
        )
        ```
        """
        return self._execute_or_queue(_WaitRandom(
            minimum_duration = minimum_duration, maximum_duration = maximum_duration
        ))

    def wait_until(
        self,
        condition_function: Callable[[], bool],
        timeout: float = 0,
        additional_wait: float = 0,
        poll_interval: float = 0.1
    ) -> Self:
        """
        **`wait_until()`:** Pauses execution until a condition evaluates to True.

        **Description:**

        Pauses execution until a given function or lambda condition evaluates to True.

        **Arguments:**

        - **`condition_function` (`Callable[[], bool]`)**
        - **`timeout` (`float`):** Seconds. Must be ≥ 0.
        - **`additional_wait` (`float`):** Seconds. Must be ≥ 0.
        - **`poll_interval` (`float`):** Seconds. Must be > 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        mouse_task = mouse.asynchronous(
            lambda: mouse.wait_until(
                condition_function = lambda: Keyboard().is_pressed(key = "shift"),
                timeout = 5,
                additional_wait = 0.5,
                poll_interval = 0.1
            )
        )
        ```
        """
        return self._execute_or_queue(_WaitUntil(
            condition_function = condition_function,
            timeout = timeout,
            additional_wait = additional_wait,
            poll_interval = poll_interval
        ))

    def _execute_or_queue(self, action):
        active_worker = _ACTIVE_WORKER_TASK.get()
        task = active_worker[1] if active_worker is not None and active_worker[0] is self else None
        if task is not None:
            if task._cancel_event.is_set() or KILL_SWITCH_EVENT.is_set(): return self
            result = self._execute_action(action, task)
        else:
            with self._execution_lock: result = self._execute_action(action)
        self.results.append(result)
        self.last_result = result
        if task is not None:
            task.results.append(result)
            task.last_result = result
        return self

    def _execute_query(self, query):
        with self._execution_lock: result = self._execute_action(query)
        active_worker = _ACTIVE_WORKER_TASK.get()
        if active_worker is not None and active_worker[0] is self:
            task = active_worker[1]
            task.results.append(result)
            task.last_result = result
        return result

    def _execute_action(self, action, task = None):
        parameters = inspect.signature(action.execute).parameters
        if task is not None and "stop_event" in parameters:
            return action.execute(stop_event = task._cancel_event)
        return action.execute()

    def _worker_loop(self):
        current_thread = threading.current_thread()
        while True:
            task = None
            try:
                task = self._task_queue.get()
                if task is None:
                    with self._worker_lock:
                        if self._worker_thread is current_thread: self._worker_thread = None
                    return
                if task._cancelled or KILL_SWITCH_EVENT.is_set(): task._done_event.set()
                else:
                    try:
                        with self._execution_lock:
                            if not task._cancelled and not KILL_SWITCH_EVENT.is_set():
                                token = _ACTIVE_WORKER_TASK.set((self, task))
                                try:
                                    if task._function is None:
                                        raise RuntimeError("An asynchronous task must have a function.")
                                    task._result = task._function()
                                finally: _ACTIVE_WORKER_TASK.reset(token)
                    except BaseException as error:
                        task._exception = error
                        if not isinstance(error, (Exception, KillSwitchTriggered)): raise
                    finally: task._done_event.set()
            except BaseException:
                if task is not None and not task._done_event.is_set():
                    task._exception = KillSwitchTriggered()
                    task._done_event.set()
            with self._worker_lock:
                if self._task_queue.empty():
                    if self._worker_thread is current_thread: self._worker_thread = None
                    return

    def _ensure_worker_running_locked(self):
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._worker_thread = threading.Thread(
                target = self._worker_loop, daemon = True, name = f"worker_thread_{id(self)}"
            )
            self._worker_thread.start()

    def _submit_task(self, task):
        with self._worker_lock:
            self._task_queue.put(task)
            self._ensure_worker_running_locked()

    def _close(self):
        with self._worker_lock:
            worker_thread = self._worker_thread
            if worker_thread is not None and worker_thread.is_alive(): self._task_queue.put(None)
        if worker_thread is not None: worker_thread.join()