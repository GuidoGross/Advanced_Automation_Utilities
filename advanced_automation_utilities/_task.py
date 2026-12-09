from ._utilities import _validate_between_range
from typing import Optional, Callable, Any
import weakref
import threading

_ACTIVE_TASKS: weakref.WeakSet = weakref.WeakSet()

class Task:
    """
    **`Task`:** Tracks an asynchronous function and provides waiting, cancellation, and results.

    **Description:**

    Represents a function submitted to a controller's background worker. It records results from operations performed through its controller, and re-raises exceptions from the function when waiting on the task.
    """
    def __init__(self) -> None:
        """
        **Description:**

        Initializes the task's execution, cancellation, and result state.

        **Returns:**

        **`None`**
        """
        self._function: Optional[Callable[[], Any]] = None
        self._cancel_event: threading.Event = threading.Event()
        self._done_event: threading.Event = threading.Event()
        self._exception: Optional[BaseException] = None
        self._cancelled: bool = False
        self.results: list[Any] = []
        self.last_result: Any = None
        self._result: Any = None
        _ACTIVE_TASKS.add(self)

    @property
    def result(self) -> Any:
        """
        **`Task().result`:** Gets the function's return value.

        **Description:**

        Returns the value produced by the asynchronous function after it completes.

        **Returns:**

        **`Any`**
        """
        return self._result

    def wait(self, timeout: Optional[float] = None) -> bool:
        """
        **`Task().wait()`:** Blocks until the task completes, is cancelled, or timeout expires.

        **Description:**

        Waits for the function to finish, for cancellation to stop its work, or until the timeout expires. If the function raises an exception, the same exception is raised in the thread calling this method.

        **Arguments:**

        - **`timeout` (`Optional[float]`):** Maximum seconds to wait. Must be ≥ 0.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        mouse_task = mouse.asynchronous(lambda: mouse.move(x = 500, y = 500))
        is_task_done = mouse_task.wait(timeout = 5)
        ```
        """
        if timeout is not None: _validate_between_range(timeout = timeout)
        is_task_done = self._done_event.wait(timeout = timeout)
        if self._exception:
            raise self._exception
        return is_task_done

    def cancel(self) -> None:
        """
        **`Task().cancel()`:** Cancels a task that has not started or is still running.

        **Description:**

        Requests cooperative cancellation. Functions that have not started are skipped, and running controller actions receive the cancellation event when supported. User code that blocks without checking the event cannot be stopped by this method.

        **Returns:**

        **`None`**

        **Example:**

        ```python
        mouse_task = mouse.asynchronous(lambda: mouse.move(x = 250, y = 500))
        image_found = screen.locate_image(
            image_path = "error.png",
            confidence = 0.9,
            match_limit = 1,
            region = (250, 250, 500, 500),
            monitor_index = 0
        )
        if image_found != (None, None): mouse_task.cancel()
        ```
        """
        self._cancelled = True
        self._cancel_event.set()

    @property
    def is_done(self) -> bool:
        """
        **`Task().is_done`:** Checks whether the task is complete or cancelled.

        **Description:**

        Returns True after the function has stopped, whether it completed, was cancelled, or ended because an exception was raised.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        keyboard_task = keyboard.asynchronous(
            lambda: keyboard.write(text = "Hello, world!", use_unicode = False)
        )
        mouse_task = mouse.asynchronous(
            lambda: mouse.wander_until(
                condition_function = lambda: keyboard_task.is_done,
                region = None,
                maximum_steps = None,
                timeout = 0,
                poll_interval = 0.1
            )
        )
        ```
        """
        return self._done_event.is_set()