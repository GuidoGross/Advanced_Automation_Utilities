from ._lock_screen import _LockScreen
from ._sleep import _Sleep
from ._sign_out import _SignOut
from ._hibernate import _Hibernate
from ._shutdown import _Shutdown
from ._restart import _Restart
from .._queueable_controller import _QueueableController
from typing import Self

class Power(_QueueableController):
    """
    **`Power`:** Manages the current session and computer power state.

    **Description:**

    Provides operations for securing the current session, ending the active user's session, and changing the computer's power state. Supports sleep, hibernation, shutdown, and restart, with optional delays for shutdown and restart.
    """
    def lock_screen(self) -> Self:
        """
        **`Power().lock_screen()`:** Locks the current session.

        **Description:**

        Prevents further interaction with the current session until it is unlocked, while leaving its applications and work running.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().lock_screen()
        ```
        """
        return self._execute_or_queue(_LockScreen())

    def sign_out(self) -> Self:
        """
        **`Power().sign_out()`:** Signs out the current user.

        **Description:**

        Ends the active user's session and closes its applications. Save work beforehand because open applications may not preserve unsaved changes.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().sign_out()
        ```
        """
        return self._execute_or_queue(_SignOut())

    def sleep(self) -> Self:
        """
        **`Power().sleep()`:** Puts the computer into sleep mode.

        **Description:**

        Suspends the computer while keeping the session state in memory so work can resume when it wakes. The available behavior may depend on the device's power configuration.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().sleep()
        ```
        """
        return self._execute_or_queue(_Sleep())

    def hibernate(self) -> Self:
        """
        **`Power().hibernate()`:** Puts the computer into hibernation mode.

        **Description:**

        Saves the current session state to storage and powers down the computer, allowing work to resume when it is turned on again.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().hibernate()
        ```
        """
        return self._execute_or_queue(_Hibernate())

    def shutdown(self, delay: int = 0) -> Self:
        """
        **`Power().shutdown()`:** Turns off the computer.

        **Description:**

        Requests that the computer shut down immediately or after the specified delay. A delay allows time to finish current activity before shutdown begins.

        **Arguments:**

        - **`delay` (`int`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().shutdown(delay = 60)
        ```
        """
        return self._execute_or_queue(_Shutdown(delay = delay))

    def restart(self, delay: int = 0) -> Self:
        """
        **`Power().restart()`:** Restarts the computer.

        **Description:**

        Ends the current session and starts the computer again, either immediately or after the specified delay. Save open work before requesting a restart.

        **Arguments:**

        - **`delay` (`int`):** Seconds. Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Power().restart(delay = 60)
        ```
        """
        return self._execute_or_queue(_Restart(delay = delay))