from ._utilities import _validate_between_range
from ._kill_switch_event import (
    KILL_SWITCH_EVENT, _register_interruptible_wait, _unregister_interruptible_wait
)
from .backend.windows.timing._waitable_timer import _WaitableEvent, _wait_for_duration
from contextvars import ContextVar
from typing import Optional, Callable, Any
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
        self._function: Optional[Callable[[], Any]] = None
        self._condition: threading.Condition = threading.Condition()
        self._cancel_event: threading.Event = _WaitableEvent()
        self._state_change_event = _WaitableEvent()
        self._done_event: threading.Event = threading.Event()
        self._exception: Optional[BaseException] = None
        self._cancelled: bool = False
        self._paused: bool = False
        self._pause_started_at: Optional[float] = None
        self._paused_duration: float = 0
        self._total_paused_duration: float = 0
        self._thread: Optional[threading.Thread] = None
        self._result: Any = None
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
                confidence = 0.9,
                match_limit = 1,
                region = (250, 250, 500, 500),
                monitor_index = 0,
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
        if timeout is not None: _validate_between_range(timeout = timeout)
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
        with self._condition:
            if self._done_event.is_set() or self._cancelled or self._paused:
                return
            self._paused = True
            self._pause_started_at = time.perf_counter()
            self._state_change_event.set()
            self._condition.notify_all()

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
        with self._condition:
            if self._done_event.is_set() or self._cancelled or not self._paused:
                return
            self._paused = False
            self._accumulate_active_pause_locked()
            self._state_change_event.set()
            self._condition.notify_all()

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
            confidence = 0.9,
            match_limit = 1,
            region = (250, 250, 500, 500),
            monitor_index = 0,
            highlight_matches = True
        )
        if image != (None, None): task.cancel()
        ```
        """
        with self._condition:
            if self._cancelled:
                return
            self._cancelled = True
            if self._paused:
                self._paused = False
                self._accumulate_active_pause_locked()
            self._cancel_event.set()
            self._state_change_event.set()
            self._condition.notify_all()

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
        with self._condition: return self._paused and not self._cancelled and not self._done_event.is_set()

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
            or KILL_SWITCH_EVENT.is_set()
            or (stop_event is not None and stop_event.is_set())
        )

    def _reset_paused_duration(self):
        with self._condition:
            self._paused_duration = 0
            if self._paused: self._pause_started_at = time.perf_counter()

    def _accumulate_active_pause_locked(self, restart_timestamp = False):
        if self._pause_started_at is None: return
        current_timestamp = time.perf_counter()
        elapsed_pause = max(0, current_timestamp - self._pause_started_at)
        self._paused_duration += elapsed_pause
        self._total_paused_duration += elapsed_pause
        self._pause_started_at = current_timestamp if restart_timestamp else None

    def _consume_paused_duration(self):
        with self._condition:
            if self._paused: self._accumulate_active_pause_locked(restart_timestamp = True)
            paused_duration = self._paused_duration
            self._paused_duration = 0
            return paused_duration

    def _total_paused_seconds(self):
        with self._condition:
            if self._paused and self._pause_started_at is not None:
                return self._total_paused_duration + max(0, time.perf_counter() - self._pause_started_at)
            return self._total_paused_duration

    def _checkpoint(self, stop_event = None):
        _register_interruptible_wait()
        try:
            events = (self._state_change_event, KILL_SWITCH_EVENT, stop_event)
            while True:
                with self._condition:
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
            remaining = max(0, duration)
            events = (self._state_change_event, KILL_SWITCH_EVENT, stop_event)
            while True:
                with self._condition:
                    if return_on_pause and self._paused:
                        return False
                    if self._is_stop_requested(stop_event):
                        return False
                    if self._paused:
                        self._state_change_event.clear()
                        wait_duration = None
                        wait_started_at = None
                        paused_before = 0
                    elif remaining > 0:
                        self._state_change_event.clear()
                        wait_duration = remaining
                        wait_started_at = time.perf_counter()
                        paused_before = self._total_paused_duration
                    else: return True
                _wait_for_duration(wait_duration, events)
                if wait_started_at is not None:
                    wait_finished_at = time.perf_counter()
                    with self._condition: paused_after = self._total_paused_seconds()
                    active_elapsed = max(
                        0, wait_finished_at - wait_started_at - (paused_after - paused_before)
                    )
                    remaining = max(0, remaining - active_elapsed)
        finally: _unregister_interruptible_wait()