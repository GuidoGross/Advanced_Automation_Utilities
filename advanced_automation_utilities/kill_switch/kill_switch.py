from ._activate import _Activate
from ._deactivate import _Deactivate
from ..controller import Controller
from ..types import KeyName
from typing import Self, Union

class KillSwitch(Controller):
    """
    **`KillSwitch`:** Enables or disables the global automation kill switch.

    **Description:**

    Provides a configurable emergency shortcut for interrupting automation. When triggered, it signals active tasks to stop and raises `KillSwitchTriggered` in automation threads. It is active by default when the package is imported, uses Ctrl + Shift + Alt + K, and can be reconfigured or deactivated.
    """
    def activate(self, *keys: Union[KeyName, str]) -> Self:
        """
        **`KillSwitch().activate()`:** Activates the global kill switch.

        **Description:**

        Listens for the configured shortcut and raises `KillSwitchTriggered` when triggered. After that, controller actions do nothing until `activate()` or `deactivate()` is called.

        **Arguments:**

        - **`*keys` (`Union[KeyName, str]`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        KillSwitch().activate("ctrl", "shift", "alt", "k")
        ```

        **Note:**

        The last key triggers the shortcut, and the previous ones are its modifiers. Without arguments, the shortcut is Ctrl + Shift + Alt + K.
        """
        if not keys: keys = ("ctrl", "shift", "alt", "k")
        return self._execute_action(_Activate(*keys))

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
        return self._execute_action(_Deactivate())

    def _execute_action(self, action):
        with self._acquire_instance_lock(): action.execute()
        return self