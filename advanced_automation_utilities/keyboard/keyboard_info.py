from ..backend.windows.keyboard._keyboard_hook import _is_pressed
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code

class KeyboardInfo:
    """
    **`KeyboardInfo`:** Reads the current physical state of keyboard keys.

    **Description:**

    Provides real-time information about the keyboard state.
    """
    def is_pressed(self, key: str) -> bool:
        """
        **`KeyboardInfo().is_pressed()`:** Returns True if the specified key is currently physically held down.

        **Description:**

        Reads the hardware state asynchronously, capturing even keys pressed outside the script.

        **Arguments:**

        - **`key` (`str`)**

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        is_shift_down = KeyboardInfo().is_pressed(key = "shift")
        ```
        """
        if not _get_virtual_key_code(key):
            raise KeyError(f"The \"{key}\" key is not valid or supported.")
        return _is_pressed(key)