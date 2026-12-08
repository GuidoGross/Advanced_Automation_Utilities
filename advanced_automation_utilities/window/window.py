from ._resize import _Resize
from ._move import _Move
from ._minimize import _Minimize
from ._restore import _Restore
from ._activate import _Activate
from ._maximize import _Maximize
from ._close import _Close
from ._active_window_title import _ActiveWindowTitle
from .._queueable_controller import _QueueableController
from typing import Self

class Window(_QueueableController):
    """
    **`Window`:** Activates and manages application windows.

    **Description:**

    Finds visible windows by their exact title and provides operations to change their size and position, adjust their display state, bring them to the foreground, or request their closure.

    **Note:**

    If multiple visible windows share a title, operations target the first match.
    """
    def resize(self, window_title: str, width: int, height: int) -> Self:
        """
        **`Window().resize()`:** Resizes a window to the specified dimensions.

        **Description:**

        Finds a visible window with the specified title and changes its width and height while preserving its current position.

        **Arguments:**

        - **`window_title` (`str`)**
        - **`width` (`int`):** Must be ≥ 1.
        - **`height` (`int`):** Must be ≥ 1.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().resize(window_title = "Untitled - Notepad", width = 800, height = 600)
        ```
        """
        return self._execute_or_queue(
            _Resize(window_title = window_title, width = width, height = height)
        )

    def move(self, window_title: str, x: int, y: int) -> Self:
        """
        **`Window().move()`:** Moves a window to the specified coordinates.

        **Description:**

        Finds a visible window with the specified title and moves it to the given screen coordinates.

        **Arguments:**

        - **`window_title` (`str`)**
        - **`x` (`int`)**
        - **`y` (`int`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().move(window_title = "Untitled - Notepad", x = 250, y = 500)
        ```
        """
        return self._execute_or_queue(_Move(window_title = window_title, x = x, y = y))

    def minimize(self, window_title: str) -> Self:
        """
        **`Window().minimize()`:** Minimizes a window by its title.

        **Description:**

        Finds a visible window with the specified title and minimizes it.

        **Arguments:**

        - **`window_title` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().minimize(window_title = "Untitled - Notepad")
        ```
        """
        return self._execute_or_queue(_Minimize(window_title = window_title))

    def restore(self, window_title: str) -> Self:
        """
        **`Window().restore()`:** Restores a window from its minimized or maximized state.

        **Description:**

        Finds a visible window with the specified title and returns it to its normal state, without requesting foreground activation.

        **Arguments:**

        - **`window_title` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().restore(window_title = "Untitled - Notepad")
        ```
        """
        return self._execute_or_queue(_Restore(window_title = window_title))

    def activate(self, window_title: str) -> Self:
        """
        **`Window().activate()`:** Restores and brings a window to the foreground.

        **Description:**

        Finds a visible window with the specified title, restores it if minimized, and requests that it be brought to the foreground.

        **Arguments:**

        - **`window_title` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().activate(window_title = "Untitled - Notepad")
        ```

        **Tip:**

        If the window is minimized, this action restores it before activation, so you do not need to call `Window().restore()` separately.
        """
        return self._execute_or_queue(_Activate(window_title = window_title))

    def maximize(self, window_title: str) -> Self:
        """
        **`Window().maximize()`:** Maximizes a window by its title.

        **Description:**

        Finds a visible window with the specified title and expands it to fill the available screen area.

        **Arguments:**

        - **`window_title` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().maximize(window_title = "Untitled - Notepad")
        ```
        """
        return self._execute_or_queue(_Maximize(window_title = window_title))

    def close(self, window_title: str) -> Self:
        """
        **`Window().close()`:** Gently closes a window by its title.

        **Description:**

        Finds a visible window with the specified title and sends a graceful close request, allowing the application to handle its normal closing behavior.

        **Arguments:**

        - **`window_title` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Window().close(window_title = "Untitled - Notepad")
        ```

        **Note:**

        This sends a close request instead of forcibly terminating the process. The application may prompt to save work or decline the request.
        """
        return self._execute_or_queue(_Close(window_title = window_title))

    @property
    def active_window_title(self) -> str:
        """
        **`Window().active_window_title`:** Gets the title of the active window.

        **Description:**

        Returns the foreground window title, or an empty string when none is active.

        **Returns:**

        **`str`**

        **Example:**

        ```python
        title = Window().active_window_title
        ```
        """
        return self._execute_query(_ActiveWindowTitle())