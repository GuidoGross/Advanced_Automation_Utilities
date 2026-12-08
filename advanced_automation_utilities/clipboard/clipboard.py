from ._set import _SetContent
from ._content import _GetContent
from ._formats import _GetFormats
from ._snapshot import _GetSnapshot
from .._queueable_controller import _QueueableController
from PIL import Image
from pathlib import Path
from typing import Optional, Self, Union

class Clipboard(_QueueableController):
    """
    **`Clipboard`:** Manages clipboard contents.

    **Description:**

    Replaces the current system clipboard contents with supported data and restores captured snapshots.
    """
    def set(self, content: object, format: Optional[str] = None) -> Self:
        """
        **`Clipboard().set()`:** Sets data in the clipboard.

        **Description:**

        Replaces clipboard contents with text, a Pillow image, file paths or a clipboard snapshot. Bytes require an explicit registered format name and must not be empty.

        **Arguments:**

        - **`content` (`object`)**
        - **`format` (`Optional[str]`):** Valid options: `"plain_text"`, `"html_text"`, `"rich_text_format"`, `"image"`, `"file_paths"`, or a custom registered format name for raw bytes.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Clipboard().set(content = "Hello, world!", format = None)
        ```
        """
        return self._execute_or_queue(_SetContent(content = content, format = format))

    def content(
        self, format: Optional[str] = None
    ) -> Optional[Union[str, Image.Image, tuple[Path, ...], bytes]]:
        """
        **`Clipboard().content()`:** Gets preferred clipboard content or a specific format.

        **Description:**

        Returns the preferred supported content or the decoded value for a requested format.

        **Arguments:**

        - **`format` (`Optional[str]`):** Valid options: `"plain_text"`, `"html_text"`, `"rich_text_format"`, `"image"`, `"file_paths"`, or a custom registered format name.

        **Returns:**

        **`Optional[Union[str, Image.Image, tuple[Path, ...], bytes]]`**

        **Example:**

        ```python
        content = Clipboard().content(format = "rich_text_format")
        ```
        """
        return self._execute_query(_GetContent(format = format))

    @property
    def formats(self) -> tuple[str, ...]:
        """
        **`Clipboard().formats`:** Gets the available clipboard format names.

        **Description:**

        Returns the unique normalized format names currently present on the clipboard.

        **Returns:**

        **`tuple[str, ...]`**

        **Example:**

        ```python
        formats = Clipboard().formats
        ```
        """
        return self._execute_query(_GetFormats())

    @property
    def snapshot(self) -> object:
        """
        **`Clipboard().snapshot`:** Captures readable clipboard formats for later restoration.

        **Description:**

        Creates an opaque snapshot of readable clipboard data that can be restored with `set()`.

        **Returns:**

        **`object`**

        **Example:**

        ```python
        snapshot = Clipboard().snapshot
        Clipboard().set(content = "Temporary content", format = None)
        Clipboard().set(content = snapshot, format = None)
        ```

        **Warning:**

        Snapshots omit clipboard formats that are unsupported or cannot be read, so restoring one may not reproduce all original clipboard data.
        """
        return self._execute_query(_GetSnapshot())