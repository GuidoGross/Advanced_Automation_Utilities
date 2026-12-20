from ._utilities import _validate_between_range
from ._kill_switch_event import (
    _KILL_SWITCH_EVENT,
    _register_interruptible_wait,
    _unregister_interruptible_wait,
    _register_callback_thread,
    _unregister_callback_thread
)
from .backend.windows.timing._waitable_timer import _WaitableEvent, _wait_for_duration
from contextvars import ContextVar
from typing import Any, Optional
import weakref
import threading
import time

_ACTIVE_TASKS = weakref.WeakSet()
_ACTIVE_TASK = ContextVar("_ACTIVE_TASK", default = None)

class Task:
    """
    **`Task`:** Tracks a scheduled asynchronous function and provides waiting, pausing, cancellation, and results.

    **Description:**

    Represents a function scheduled through `Scheduler`. It tracks completion and pause state, stores the callback's return value, and re-raises exceptions when waiting on the task.
    """
    def __init__(self) -> None:
        """
        **Description:**

        Initializes the task's execution, pause, cancellation, and result state.

        **Returns:**

        **`None`**
        """
        self._lock = threading.RLock()
        self._cancel_event = _WaitableEvent()
        self._state_change_event = _WaitableEvent()
        self._done_event = threading.Event()
        self._exception = None
        self._cancelled = False
        self._paused = False
        self._pause_started_at = None
        self._paused_duration = 0
        self._thread = None
        self._result = None
        _ACTIVE_TASKS.add(self)

    @property
    def result(self) -> Any:
        """
        **`Task().result`:** Gets the function's return value.

        **Description:**

        Returns the value produced by the scheduled function after it completes, or the most recent return value for repeating tasks.

        **Returns:**

        **`Any`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.once(
            lambda: Screen().locate_image(
                image_path = "button.png",
                region = (250, 250, 500, 500),
                monitor_index = 0,
                confidence = 0.9,
                match_limit = 1,
                highlight_matches = True
            )
        )
        task.wait()
        button_position = task.result
        ```
        """
        return self._result

    def wait(self, timeout: Optional[float] = None) -> bool:
        """
        **`Task().wait()`:** Blocks until the task completes, is cancelled, or timeout expires.

        **Description:**

        Waits for the task to finish, for cancellation to stop its work, or until the timeout expires. If the function raises an exception, the same exception is raised in the thread calling this method.

        **Arguments:**

        - **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        scheduler = Scheduler()
        mouse_task = scheduler.once(lambda: Mouse().move(x = 250, y = 500))
        is_task_done = mouse_task.wait(timeout = 5)
        ```
        """
        _validate_between_range(timeout = timeout)
        is_task_done = self._done_event.wait(timeout = timeout)
        if is_task_done and self._exception is not None:
            raise self._exception
        return is_task_done

    def pause(self) -> None:
        """
        **`Task().pause()`:** Pauses a scheduled task until resumed or cancelled.

        **Description:**

        Requests cooperative pausing. Pending delays, interval waits, and supported library actions pause without losing remaining wait time. User code that blocks without checking task state pauses once control reaches the next wait or library action.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().move(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        task.pause()
        ```
        """
        with self._lock:
            if self._done_event.is_set() or self._cancelled or self._paused:
                return
            self._paused = True
            self._pause_started_at = time.perf_counter()
            self._state_change_event.set()

    def resume(self) -> None:
        """
        **`Task().resume()`:** Resumes a previously paused task.

        **Description:**

        Clears the pause state and resumes any remaining delay, interval wait, or supported library action. Has no effect if the task is not paused, already completed, or cancelled.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().move(x = 250, y = 500),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        task.pause()
        Timing().wait(2.5)
        task.resume()
        ```
        """
        with self._lock:
            if self._done_event.is_set() or self._cancelled or not self._paused:
                return
            self._end_pause()
            self._state_change_event.set()

    def cancel(self) -> None:
        """
        **`Task().cancel()`:** Cancels a task that has not started or is still running.

        **Description:**

        Requests cooperative cancellation. Functions that have not started are skipped, paused tasks are unblocked immediately, and running controller or timing actions receive the cancellation signal when supported. User code that blocks without checking task state cannot be stopped by this method.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.once(callback = lambda: Mouse().move(x = 250, y = 500), delay = 0)
        image = Screen().locate_image(
            image_path = "button.png",
            region = (250, 250, 500, 500),
            monitor_index = 0,
            confidence = 0.9,
            match_limit = 1,
            highlight_matches = True
        )
        if image != (None, None): task.cancel()
        ```
        """
        with self._lock:
            if self._cancelled:
                return
            self._cancelled = True
            if self._paused: self._end_pause()
            self._cancel_event.set()
            self._state_change_event.set()

    @property
    def is_paused(self) -> bool:
        """
        **`Task().is_paused`:** Checks whether the task is currently paused.

        **Description:**

        Returns True while the task is paused and has neither completed nor been cancelled.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        scheduler = Scheduler()
        task = scheduler.every(
            interval = 5,
            callback = lambda: Mouse().click(),
            delay = 0,
            times = None,
            interval_mode = "after_completion"
        )
        task.pause()
        paused = task.is_paused
        ```
        """
        with self._lock: return self._paused and not self._cancelled and not self._done_event.is_set()

    @property
    def is_done(self) -> bool:
        """
        **`Task().is_done`:** Checks whether the task is complete or cancelled.

        **Description:**

        Returns True after the task has stopped, whether it completed, was cancelled, or ended because an exception was raised.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        scheduler = Scheduler()
        keyboard_task = scheduler.once(
            delay = 0, callback = lambda: Keyboard().write(text = "Hello, world!", use_unicode = False)
        )
        mouse_task = scheduler.once(
            delay = 0,
            callback = lambda: Mouse().wander_until(
                condition_function = lambda: keyboard_task.is_done,
                region = (250, 250, 500, 500),
                maximum_steps = 3,
                timeout = 5,
                additional_wait = 0.5,
                poll_interval = 0.1
            )
        )
        ```
        """
        return self._done_event.is_set()

    def _is_stop_requested(self, stop_event = None):
        return (
            self._cancelled
            or _KILL_SWITCH_EVENT.is_set()
            or (stop_event is not None and stop_event.is_set())
        )

    def _attach_thread(self, thread):
        self._thread = thread

    def _run_callback(self, callback):
        token = _ACTIVE_TASK.set(self)
        _register_callback_thread()
        try: self._result = callback()
        finally:
            _unregister_callback_thread()
            _ACTIVE_TASK.reset(token)

    def _fail(self, exception):
        self._exception = exception

    def _end_pause(self):
        self._paused = False
        self._paused_duration += time.perf_counter() - self._pause_started_at

    def _get_active_time(self):
        with self._lock:
            current_time = self._pause_started_at if self._paused else time.perf_counter()
            return current_time - self._paused_duration

    def _checkpoint(self, stop_event = None):
        _register_interruptible_wait()
        try:
            events = (self._state_change_event, _KILL_SWITCH_EVENT, stop_event)
            while True:
                with self._lock:
                    if self._is_stop_requested(stop_event):
                        return False
                    if not self._paused:
                        return True
                    self._state_change_event.clear()
                _wait_for_duration(None, events)
        finally: _unregister_interruptible_wait()

    def _wait_with_pause(self, duration, stop_event = None, return_on_pause = False):
        _register_interruptible_wait()
        try:
            events = (self._state_change_event, _KILL_SWITCH_EVENT, stop_event)
            end_time = self._get_active_time() + duration
            while True:
                with self._lock:
                    if return_on_pause and self._paused:
                        return False
                    if self._is_stop_requested(stop_event):
                        return False
                    remaining = end_time - self._get_active_time()
                    if not self._paused and remaining <= 0:
                        return True
                    self._state_change_event.clear()
                    wait_duration = None if self._paused else remaining
                _wait_for_duration(wait_duration, events)
        finally: _unregister_interruptible_wait()

def _is_stop_requested(stop_event = None):
    task = _ACTIVE_TASK.get()
    if task is not None: return task._is_stop_requested(stop_event)
    return _KILL_SWITCH_EVENT.is_set() or (stop_event is not None and stop_event.is_set())

def _should_stop(stop_event = None):
    task = _ACTIVE_TASK.get()
    if task is None: return _is_stop_requested(stop_event)
    return not task._checkpoint(stop_event)

def _get_active_time():
    task = _ACTIVE_TASK.get()
    return time.perf_counter() if task is None else task._get_active_time()