from ._class_read_write_lock import _ClassReadWriteLock
from .task import _ACTIVE_TASK
from ._kill_switch_event import KILL_SWITCH_EVENT
from typing import ClassVar, Self, Any
from contextlib import contextmanager
import threading
import inspect

class Controller:
    """
    **`Controller`:** Base class for library controller instances.

    **Description:**

    Provides shared execution and locking behavior for controller classes such as `Mouse`, `Keyboard`, and `Clipboard`. Use this type to identify controller instances; create instances through their concrete controller classes.
    """
    _class_lock: ClassVar[_ClassReadWriteLock] = _ClassReadWriteLock()

    def __init__(self) -> None:
        """
        **Description:**

        Initializes the shared state for a controller instance.

        **Returns:**

        **`None`**
        """
        self._execution_lock: threading.RLock = threading.RLock()
        self.result: Any = None

    def __init_subclass__(cls: type[Self], **kwargs: Any) -> None:
        """
        **Description:**

        Creates a class-level lock for each controller subclass and forwards class keywords to the next initialization hook.

        **Returns:**

        **`None`**
        """
        super().__init_subclass__(**kwargs)
        cls._class_lock: _ClassReadWriteLock = _ClassReadWriteLock()

    def _execute_action(self, action):
        task = _ACTIVE_TASK.get()
        if task is not None:
            if not task._checkpoint(): return self
        elif KILL_SWITCH_EVENT.is_set(): return self
        with self._acquire_instance_lock():
            if task is not None:
                if not task._checkpoint():
                    return self
            elif KILL_SWITCH_EVENT.is_set():
                return self
            result = self._run_callable_action(action, task)
        self.result = result
        return self

    def _execute_query(self, query):
        with self._acquire_instance_lock(): return self._run_callable_action(query)

    def _run_callable_action(self, action, task = None):
        parameters = inspect.signature(action.execute).parameters
        if task is not None and "stop_event" in parameters:
            return action.execute(stop_event = task._cancel_event)
        return action.execute()

    @contextmanager
    def _acquire_instance_lock(self):
        class_lock = type(self)._class_lock
        class_lock.acquire_shared()
        try:
            self._execution_lock.acquire()
            try: yield
            finally: self._execution_lock.release()
        finally: class_lock.release_shared()