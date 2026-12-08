from ._start import _Start
from ._kill import _Kill
from ._is_running import _IsRunning
from ._id import _GetId
from .._queueable_controller import _QueueableController
from typing import Self, Union

class Process(_QueueableController):
    """
    **`Process`:** Provides process management capabilities.

    **Description:**

    Provides process control for integrating external programs into automation workflows and coordinating them with other tasks.
    """
    def start(self, executable_path: str) -> Self:
        """
        **`Process().start()`:** Starts an executable or command script.

        **Description:**

        Starts an `.exe`, `.com`, `.bat`, or `.cmd` file. Executables run with their parent directory as the working directory.

        **Arguments:**

        - **`executable_path` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Process().start(executable_path = "notepad.exe")
        ```
        """
        return self._execute_or_queue(_Start(executable_path = executable_path))

    def kill(self, process: str, force: bool = True) -> Self:
        """
        **`Process().kill()`:** Terminates an active process by its name.

        **Description:**

        Finds running processes whose names match the requested name (case-insensitively) and attempts to terminate each match.

        **Arguments:**

        - **`process` (`str`)**
        - **`force` (`bool`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Process().kill(process = "notepad.exe", force = True)
        ```

        **Note:**

        On Windows, `force = False` calls `terminate()`, which is equivalent to `kill()` and does not request a normal application close.

        **Warning:**

        A process name can match multiple instances, and unsaved work may be lost. Use `id()` to inspect matching process IDs before calling.
        """
        return self._execute_or_queue(_Kill(process = process, force = force))

    def is_running(self, process: str) -> bool:
        """
        **`Process().is_running()`:** Checks whether a process with the given name is running.

        **Description:**

        Checks the active process list for a process with the specified name.

        **Arguments:**

        - **`process` (`str`)**

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        is_running = Process().is_running(process = "notepad.exe")
        ```
        """
        return self._execute_query(_IsRunning(process = process))

    def id(self, process: str) -> Union[int, list[int], None]:
        """
        **`Process().id()`:** Returns the process ID or IDs matching a process name.

        **Description:**

        Finds running processes by name without distinguishing uppercase and lowercase letters. Returns an integer for one match, a list for multiple matches, or `None` when none match.

        **Arguments:**

        - **`process` (`str`)**

        **Returns:**

        **`Union[int, list[int], None]`**

        **Example:**

        ```python
        process_id = Process().id(process = "notepad.exe")
        ```
        """
        return self._execute_query(_GetId(process = process))