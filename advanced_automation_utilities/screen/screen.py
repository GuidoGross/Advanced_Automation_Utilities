from ._locate_image import _LocateImage
from ._read_text import _ReadText
from ._locate_text import _LocateText
from ._take_screenshot import _TakeScreenshot
from ._resolution import _GetResolution
from ._width import _GetWidth
from ._height import _GetHeight
from ._pixel_color import _GetPixelColor
from ._pixel_matches_color import _PixelMatchesColor
from ._on_screen import _IsOnScreen
from ._work_area import _GetWorkArea
from ..types import ColorFormat, PixelColor
from typing import Optional, Union, Iterable
lazy import mss.base

class Screen:
    """
    **`Screen`:** Captures screenshots and locates or reads visual content.

    **Description:**

    Advanced computer vision leveraging OpenCV and native Windows OCR. Read text from specific regions, locate UI elements via template matching, and interact with pixel-perfect accuracy across multi-monitor setups without requiring external cloud services.
    """
    def take_screenshot(
        self,
        region: Optional[tuple[int, int, int, int]] = None,
        monitor_index: int = 0,
        save_path: Optional[str] = None
    ) -> mss.base.ScreenShot:
        """
        **`Screen().take_screenshot()`:** Takes a screenshot of the screen or a specific region.

        **Description:**

        Takes a screenshot using `mss`. Optionally saves it to a file. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        **Arguments:**

        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.
        - **`save_path` (`Optional[str]`):** Must be a valid file path.

        **Returns:**

        **`mss.base.ScreenShot`**

        **Example:**

        ```python
        screenshot = Screen().take_screenshot(
            region = (250, 250, 500, 500), monitor_index = 0, save_path = "screenshot.png"
        )
        ```
        """
        return _TakeScreenshot(
            region = region, monitor_index = monitor_index, save_path = save_path
        ).execute()

    def locate_image(
        self,
        image_path: str,
        region: Optional[tuple[int, int, int, int]] = None,
        monitor_index: int = 0,
        confidence: float = 0.9,
        match_limit: Optional[int] = 1,
        highlight_matches: bool = False
    ) -> Union[tuple[Optional[int], Optional[int]], list[tuple[int, int]]]:
        """
        **`Screen().locate_image()`:** Searches for a template image on the screen and returns its central coordinates.

        **Description:**

        Takes a screenshot and uses OpenCV Template Matching (`TM_CCOEFF_NORMED`) to find the image in the specified region. `match_limit` controls how many matches are returned, from best to worst, without overlapping. By default, only the best match is returned. Use `None` to return every match. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        When `highlight_matches` is enabled, each match is drawn as a green, unfilled outline for a few seconds. The overlay is displayed asynchronously and temporarily hidden during screen captures performed by the library.

        **Arguments:**

        - **`image_path` (`str`):** Must be a valid file path.
        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.
        - **`confidence` (`float`):** Must be ≥ 0 and ≤ 1.
        - **`match_limit` (`Optional[int]`):** Must be ≥ 1.
        - **`highlight_matches` (`bool`)**

        **Returns:**

        **`Union[tuple[Optional[int], Optional[int]], list[tuple[int, int]]]`:** Format: (x, y) or a list of them.

        **Example:**

        ```python
        x, y = Screen().locate_image(
            image_path = "button.png",
            region = (250, 250, 500, 500),
            monitor_index = 0,
            confidence = 0.9,
            match_limit = 1,
            highlight_matches = True
        )
        ```
        """
        return _LocateImage(
            image_path = image_path,
            region = region,
            monitor_index = monitor_index,
            confidence = confidence,
            match_limit = match_limit,
            highlight_matches = highlight_matches
        ).execute()

    def read_text(self, region: Optional[tuple[int, int, int, int]] = None, monitor_index: int = 0) -> str:
        """
        **`Screen().read_text()`:** Uses OCR to extract all readable text from the screen or a specific region.

        **Description:**

        Leverages the native Windows OCR API to extract all readable text from the screen or a specific region. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        **Arguments:**

        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.

        **Returns:**

        **`str`**

        **Example:**

        ```python
        text = Screen().read_text(region = (250, 250, 500, 500), monitor_index = 0)
        ```
        """
        return _ReadText(region = region, monitor_index = monitor_index).execute()

    def locate_text(
        self,
        text: str,
        region: Optional[tuple[int, int, int, int]] = None,
        monitor_index: int = 0,
        exact_match: bool = False,
        match_limit: Optional[int] = 1,
        highlight_matches: bool = False
    ) -> Union[tuple[Optional[int], Optional[int]], list[tuple[int, int]]]:
        """
        **`Screen().locate_text()`:** Uses OCR to find text and returns coordinates for its matches.

        **Description:**

        Leverages the native Windows OCR API to find matching text within the specified region. `match_limit` controls how many matching lines are returned. By default, only the first matching line is returned. Use `None` to return every matching line. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        When `highlight_matches` is enabled, each match is drawn as a green, unfilled outline for a few seconds. The overlay is displayed asynchronously and temporarily hidden during screen captures performed by the library.

        **Arguments:**

        - **`text` (`str`)**
        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.
        - **`exact_match` (`bool`)**
        - **`match_limit` (`Optional[int]`):** Must be ≥ 1.
        - **`highlight_matches` (`bool`)**

        **Returns:**

        **`Union[tuple[Optional[int], Optional[int]], list[tuple[int, int]]]`:** Format: (x, y) or a list of them.

        **Example:**

        ```python
        x, y = Screen().locate_text(
            text = "Submit",
            region = (250, 250, 500, 500),
            monitor_index = 0,
            exact_match = True,
            match_limit = 1,
            highlight_matches = True
        )
        ```
        """
        return _LocateText(
            text = text,
            region = region,
            monitor_index = monitor_index,
            exact_match = exact_match,
            match_limit = match_limit,
            highlight_matches = highlight_matches
        ).execute()

    @property
    def resolution(self) -> tuple[int, int]:
        """
        **`Screen().resolution`:** Gets the resolution of the primary screen.

        **Description:**

        Returns the primary screen resolution as a tuple.

        **Returns:**

        **`tuple[int, int]`:** Format: (width, height).

        **Example:**

        ```python
        width, height = Screen().resolution
        ```
        """
        return _GetResolution().execute()

    @property
    def width(self) -> int:
        """
        **`Screen().width`:** Gets the width of the primary screen.

        **Description:**

        Returns the primary screen width as an integer.

        **Returns:**

        **`int`**

        **Example:**

        ```python
        width = Screen().width
        ```
        """
        return _GetWidth().execute()

    @property
    def height(self) -> int:
        """
        **`Screen().height`:** Gets the height of the primary screen.

        **Description:**

        Returns the primary screen height as an integer.

        **Returns:**

        **`int`**

        **Example:**

        ```python
        height = Screen().height
        ```
        """
        return _GetHeight().execute()

    def pixel_color(self, x: int, y: int, format: ColorFormat = "rgb") -> PixelColor:
        """
        **`Screen().pixel_color()`:** Gets the RGB or hexadecimal color of a pixel.

        **Description:**

        Returns the color at the specified screen coordinate.

        **Arguments:**

        - **`x` (`int`)**
        - **`y` (`int`)**
        - **`format` (`ColorFormat`):** Valid options: `"rgb"`, `"hexadecimal"`. Matching is case-insensitive.

        **Returns:**

        **`PixelColor`**

        **Example:**

        ```python
        pixel_color = Screen().pixel_color(x = 250, y = 500, format = "hexadecimal")
        ```
        """
        return _GetPixelColor(x, y, format).execute()

    def pixel_matches_color(
        self,
        x: int,
        y: int,
        expected_color: Union[PixelColor, Iterable[PixelColor]],
        tolerance: float = 0.9
    ) -> bool:
        """
        **`Screen().pixel_matches_color()`:** Checks whether a pixel matches a color.

        **Description:**

        Compares the pixel at the specified coordinates with the expected color and tolerance.

        **Arguments:**

        - **`x` (`int`)**
        - **`y` (`int`)**
        - **`expected_color` (`Union[PixelColor, Iterable[PixelColor]]`)**
        - **`tolerance` (`float`):** Must be ≥ 0 and ≤ 1.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        matches = Screen().pixel_matches_color(
            x = 250, y = 500, expected_color = (255, 255, 255), tolerance = 0.9
        )
        ```
        """
        return _PixelMatchesColor(x, y, expected_color, tolerance).execute()

    def on_screen(
        self, x: int, y: int, region: Optional[tuple[int, int, int, int]] = None, monitor_index: int = 0
    ) -> bool:
        """
        **`Screen().on_screen()`:** Checks whether coordinates are within a screen or region.

        **Description:**

        Verifies that the specified coordinates fall inside the designated screen or region. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        **Arguments:**

        - **`x` (`int`)**
        - **`y` (`int`)**
        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        is_visible = Screen().on_screen(x = 250, y = 500, region = (250, 250, 500, 500), monitor_index = 0)
        ```
        """
        return _IsOnScreen(x, y, region = region, monitor_index = monitor_index).execute()

    @property
    def work_area(self) -> tuple[int, int, int, int]:
        """
        **`Screen().work_area`:** Gets the primary screen work area, excluding the taskbar.

        **Description:**

        Returns the boundaries of the primary screen's usable work area.

        **Returns:**

        **`tuple[int, int, int, int]`:** Format: (left, top, right, bottom).

        **Example:**

        ```python
        left, top, right, bottom = Screen().work_area
        ```
        """
        return _GetWorkArea().execute()