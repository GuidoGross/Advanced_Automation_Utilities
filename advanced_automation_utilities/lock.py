from .controller import Controller
from typing import Union, Generator
from contextlib import ExitStack, contextmanager

@contextmanager
def lock(*targets: Union[Controller, type[Controller]]) -> Generator[None, None, None]:
    """
    **`lock()`:** Acquires an exclusive reentrant lock over one or more controllers or controller classes.

    **Description:**

    Serializes sequences of operations across threads without blocking unrelated controllers. Passing a controller instance locks only that instance, while passing a concrete controller class locks all instances of that controller type. Targets are ordered deterministically to prevent deadlocks when locking multiple controllers together.

    Accepts the controllers that act on the system: `Mouse`, `Keyboard`, `Sound`, `Clipboard`, `Process`, `File`, `Window`, `Power`, and `KillSwitch`. `Screen`, `Timing`, and `Scheduler` cannot be locked, because they do not perform actions that other threads could interleave with.

    **Arguments:**

    - **`*targets` (`Union[Controller, type[Controller]]`)**

    **Returns:**

    **`Generator[None, None, None]`**

    **Example:**

    ```python
    mouse = Mouse()
    with lock(mouse):
        mouse.move(500, 500)
        Timing().wait(2.5)
        mouse.click(500, 500)
    ```

    **Warning:**

    If a scheduled task is paused while holding a `lock()`, other threads waiting on the same controller instance or class remain blocked until the task resumes or is cancelled. Acquiring a class-wide lock inside a block that already holds an instance lock of the same controller in the same thread raises `RuntimeError`.
    """
    if not targets:
        raise ValueError("At least one controller instance or concrete controller class must be provided.")
    normalized_targets = []
    seen_target_keys = set()
    for target in targets:
        if isinstance(target, type) and issubclass(target, Controller) and target is not Controller:
            target_key = (True, id(target))
            sort_key = (id(target), 0, id(target))
        elif isinstance(target, Controller):
            target_key = (False, id(target))
            sort_key = (id(type(target)), 1, id(target))
        else:
            raise TypeError(
                "Targets passed to lock() must be controller instances or concrete controller classes."
            )
        if target_key in seen_target_keys: continue
        seen_target_keys.add(target_key)
        normalized_targets.append((sort_key, target_key[0], target))
    normalized_targets.sort(key = lambda item: item[0])
    with ExitStack() as stack:
        for _, is_class, target in normalized_targets:
            if is_class:
                class_lock = target._class_lock
                class_lock.acquire_exclusive()
                stack.callback(class_lock.release_exclusive)
            else: stack.enter_context(target._acquire_instance_lock())
        yield