from ._activate import _Activate
from ._deactivate import _Deactivate
from .._queueable_controller import _QueueableController
from typing import Self

class KillSwitch(_QueueableController):
    """
    **`KillSwitch`:** Enables or disables the global automation kill switch.

    **Description:**

    Provides a configurable emergency shortcut for interrupting automation. When triggered, it signals active tasks to stop and raises `KillSwitchTriggered` in automation threads. It is active by default when the package is imported, uses Ctrl + Shift + Alt + K, and can be reconfigured or deactivated.
    """
    def activate(self, *keys: str) -> Self:
        """
        **`KillSwitch().activate()`:** Activates the global kill switch.

        **Description:**

        Listens for the configured shortcut and raises `KillSwitchTriggered` when triggered.

        **Arguments:**

        - **`*keys` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        KillSwitch().activate("ctrl", "shift", "alt", "k")
        ```
        """
        if not keys: keys = ("ctrl", "shift", "alt", "k")
        return self._execute_or_queue(_Activate(*keys))

    def deactivate(self) -> Self:
        """
        **`KillSwitch().deactivate()`:** Deactivates the global kill switch.

        **Description:**

        Unregisters the configured shortcut and clears the global trigger signal.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        KillSwitch().deactivate()
        ```
        """
        return self._execute_or_queue(_Deactivate())