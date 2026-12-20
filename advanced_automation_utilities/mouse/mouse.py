from .mouse_physics import MousePhysics
from ._move import _Move
from ._hold_click import _HoldClick
from ._release_click import _ReleaseClick
from ._click import _Click
from ._drag_and_drop import _DragAndDrop
from ._scroll import _Scroll
from ._scroll_until import _ScrollUntil
from ._wander import _Wander
from ._wander_until import _WanderUntil
from ._coordinates import _GetCoordinates
from ._x import _GetX
from ._y import _GetY
from ._pixel_color import _GetPixelColor
from ._pixel_matches_color import _PixelMatchesColor
from ._on_screen import _IsOnScreen
from ..controller import Controller
from ..types import ColorFormat, MouseButton, PixelColor, ScrollDirection
from typing import Optional, Self, Callable, Union, Iterable

class Mouse(Controller):
    """
    **`Mouse`:** Controls mouse movement, clicks, scrolling, and cursor wandering.

    **Description:**

    Native pointer manipulation governed by Bézier-curve physics to simulate authentic human behavior. Perform smooth movements, random wandering, and complex dragging operations while remaining undetected by simple anti-bot mechanisms.
    """
    def __init__(self, physics: Optional[MousePhysics] = None) -> None:
        """
        **Description:**

        Initializes the Mouse controller.

        **Arguments:**

        - **`physics` (`Optional[MousePhysics]`)**

        **Returns:**

        **`None`**
        """
        super().__init__()
        self.physics = physics or MousePhysics()

    def move(self, x: int, y: int) -> Self:
        """
        **`Mouse().move()`:** Moves the pointer to the specified coordinates smoothly based on the configured physics.

        **Description:**

        Generates a realistic Bézier curve from the current pointer location to the target. The trajectory, speed, and overshoots are governed by `MousePhysics`.

        **Arguments:**

        - **`x` (`int`)**
        - **`y` (`int`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().move(x = 250, y = 500)
        ```

        **Note:**

        Because it uses Bézier curves, the mouse will naturally curve and accelerate/decelerate just like a real human hand.
        """
        return self._execute_action(_Move(x = x, y = y, physics = self.physics))

    def hold_click(
        self, x: Optional[int] = None, y: Optional[int] = None, button: MouseButton = "left"
    ) -> Self:
        """
        **`Mouse().hold_click()`:** Holds down a mouse button at specified coordinates.

        **Description:**

        Sends the physical `DOWN` signal for the mouse button without releasing it.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`button` (`MouseButton`):** Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().hold_click(x = 250, y = 500, button = "left")
        ```

        **Warning:**

        Always ensure you eventually call `release_click()` to avoid leaving the system in a locked state.
        """
        return self._execute_action(_HoldClick(x = x, y = y, button = button, physics = self.physics))

    def release_click(
        self, x: Optional[int] = None, y: Optional[int] = None, button: MouseButton = "left"
    ) -> Self:
        """
        **`Mouse().release_click()`:** Releases a previously held mouse button at specified coordinates.

        **Description:**

        Sends the physical `UP` signal for the mouse button.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`button` (`MouseButton`):** Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().release_click(x = 250, y = 500, button = "left")
        ```
        """
        return self._execute_action(_ReleaseClick(x = x, y = y, button = button, physics = self.physics))

    def click(
        self,
        x: Optional[int] = None,
        y: Optional[int] = None,
        button: MouseButton = "left",
        clicks: int = 1
    ) -> Self:
        """
        **`Mouse().click()`:** Clicks the mouse at specified coordinates.

        **Description:**

        Simulates a physical click (DOWN and UP events) with a customizable, randomized delay in between.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`button` (`MouseButton`):** Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.
        - **`clicks` (`int`):** Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().click(x = 250, y = 500, button = "left", clicks = 1)
        ```

        **Tip:**

        Passing `x` and `y` automatically moves the pointer to that location before clicking. It is exactly equivalent to `Mouse().move().click()`.
        """
        return self._execute_action(
            _Click(x = x, y = y, button = button, clicks = clicks, physics = self.physics)
        )

    def double_click(
        self, x: Optional[int] = None, y: Optional[int] = None, button: MouseButton = "left"
    ) -> Self:
        """
        **`Mouse().double_click()`:** Performs a double click at specified coordinates.

        **Description:**

        A convenient wrapper around `click()` that forces `clicks = 2`.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`button` (`MouseButton`):** Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().double_click(x = 250, y = 500, button = "left")
        ```
        """
        return self.click(x = x, y = y, button = button, clicks = 2)

    def right_click(self, x: Optional[int] = None, y: Optional[int] = None, clicks: int = 1) -> Self:
        """
        **`Mouse().right_click()`:** Performs a right click at specified coordinates.

        **Description:**

        A convenient wrapper around `click()` that forces `button = "right"`.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`clicks` (`int`):** Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().right_click(x = 250, y = 500, clicks = 1)
        ```
        """
        return self.click(x = x, y = y, button = "right", clicks = clicks)

    def middle_click(self, x: Optional[int] = None, y: Optional[int] = None, clicks: int = 1) -> Self:
        """
        **`Mouse().middle_click()`:** Performs a middle click at specified coordinates.

        **Description:**

        A convenient wrapper around `click()` that forces `button = "middle"`.

        **Arguments:**

        - **`x` (`Optional[int]`)**
        - **`y` (`Optional[int]`)**
        - **`clicks` (`int`):** Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().middle_click(x = 250, y = 500, clicks = 1)
        ```
        """
        return self.click(x = x, y = y, button = "middle", clicks = clicks)

    def drag_and_drop(
        self, start_x: int, start_y: int, end_x: int, end_y: int, button: MouseButton = "left"
    ) -> Self:
        """
        **`Mouse().drag_and_drop()`:** Drags an item from start to end coordinates smoothly, based on the configured physics.

        **Description:**

        Moves to the start coordinates, holds the specified button, waits, smoothly moves to the end coordinates, waits again, and releases the button.

        **Arguments:**

        - **`start_x` (`int`)**
        - **`start_y` (`int`)**
        - **`end_x` (`int`)**
        - **`end_y` (`int`)**
        - **`button` (`MouseButton`):** Valid options: `"left"`, `"right"`, `"middle"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().drag_and_drop(start_x = 250, start_y = 500, end_x = 750, end_y = 250, button = "left")
        ```

        **Note:**

        Short pauses are automatically inserted before moving and before releasing to simulate a human confirming the grab and drop actions.
        """
        return self._execute_action(
            _DragAndDrop(
                start_x = start_x,
                start_y = start_y,
                end_x = end_x,
                end_y = end_y,
                button = button,
                physics = self.physics
            )
        )

    def scroll(self, amount: int, direction: ScrollDirection = "down") -> Self:
        """
        **`Mouse().scroll()`:** Scrolls the mouse wheel by the specified amount in the specified direction.

        **Description:**

        Sends discrete mouse wheel signals to scroll the active window.

        **Arguments:**

        - **`amount` (`int`):** Must be ≥ 0.
        - **`direction` (`ScrollDirection`):** Valid options: `"up"`, `"down"`, `"left"`, `"right"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().scroll(amount = 1_000, direction = "down")
        ```
        """
        return self._execute_action(
            _Scroll(amount = amount, direction = direction, physics = self.physics)
        )

    def scroll_until(
        self,
        condition_function: Callable[[], bool],
        amount: Optional[int] = None,
        direction: ScrollDirection = "down",
        timeout: Optional[float] = None,
        additional_wait: float = 0,
        poll_interval: float = 0.1
    ) -> Self:
        """
        **`Mouse().scroll_until()`:** Scrolls the mouse wheel continuously until a condition is met.

        **Description:**

        Scrolls step by step until either the `condition_function` is met or the `amount`/`timeout` is reached. By default, `amount` is `None` and the amount scrolled has no limit.

        **Arguments:**

        - **`condition_function` (`Callable[[], bool]`)**
        - **`amount` (`Optional[int]`):** Must be ≥ 0.
        - **`direction` (`ScrollDirection`):** Valid options: `"up"`, `"down"`, `"left"`, `"right"`. Matching is case-insensitive.
        - **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.
        - **`additional_wait` (`float`):** Seconds. Must be ≥ 0.
        - **`poll_interval` (`float`):** Seconds. Must be > 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().scroll_until(
            condition_function = lambda: Keyboard().is_pressed(key = "shift"),
            amount = 1_000,
            direction = "down",
            timeout = 5,
            additional_wait = 0.5,
            poll_interval = 0.1
        )
        ```
        """
        return self._execute_action(
            _ScrollUntil(
                condition_function = condition_function,
                amount = amount,
                direction = direction,
                timeout = timeout,
                additional_wait = additional_wait,
                poll_interval = poll_interval,
                physics = self.physics
            )
        )

    def wander(
        self,
        duration: float = 10,
        region: Optional[tuple[int, int, int, int]] = None,
        maximum_steps: Optional[int] = None
    ) -> Self:
        """
        **`Mouse().wander()`:** Simulates idle mouse wandering by moving the pointer around randomly.

        **Description:**

        Generates erratic but smooth Bézier movements around a specific region, to keep the computer awake or simulate idle human activity.

        **Arguments:**

        - **`duration` (`float`):** Seconds. Must be ≥ 0.
        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`maximum_steps` (`Optional[int]`):** Must be ≥ 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().wander(duration = 10, region = (250, 250, 500, 500), maximum_steps = 3)
        ```

        **Note:**

        Although random, the movements generally tend toward the center of the region.
        """
        return self._execute_action(_Wander(duration, region, maximum_steps, physics = self.physics))

    def wander_until(
        self,
        condition_function: Callable[[], bool],
        region: Optional[tuple[int, int, int, int]] = None,
        maximum_steps: Optional[int] = None,
        timeout: Optional[float] = None,
        additional_wait: float = 0,
        poll_interval: float = 0.1
    ) -> Self:
        """
        **`Mouse().wander_until()`:** Simulates idle mouse wandering continuously until a condition is met.

        **Description:**

        Executes the wander logic until the `condition_function` is met or the `maximum_steps`/`timeout` is reached.

        **Arguments:**

        - **`condition_function` (`Callable[[], bool]`)**
        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`maximum_steps` (`Optional[int]`):** Must be ≥ 0.
        - **`timeout` (`Optional[float]`):** Seconds. Must be ≥ 0.
        - **`additional_wait` (`float`):** Seconds. Must be ≥ 0.
        - **`poll_interval` (`float`):** Seconds. Must be > 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Mouse().wander_until(
            condition_function = lambda: Keyboard().is_pressed(key = "shift"),
            region = (250, 250, 500, 500),
            maximum_steps = 3,
            timeout = 5,
            additional_wait = 0.5,
            poll_interval = 0.1
        )
        ```
        """
        return self._execute_action(
            _WanderUntil(
                condition_function = condition_function,
                region = region,
                maximum_steps = maximum_steps,
                timeout = timeout,
                additional_wait = additional_wait,
                poll_interval = poll_interval,
                physics = self.physics
            )
        )

    @property
    def coordinates(self) -> tuple[int, int]:
        """
        **`Mouse().coordinates`:** Gets the current (X, Y) coordinates of the pointer.

        **Description:**

        Reads the system's pointer position and returns it as a tuple.

        **Returns:**

        **`tuple[int, int]`:** Format: (x, y).

        **Example:**

        ```python
        x, y = Mouse().coordinates
        ```
        """
        return self._execute_query(_GetCoordinates())

    @property
    def x(self) -> int:
        """
        **`Mouse().x`:** Gets the current X coordinate of the pointer.

        **Description:**

        Reads the system's pointer position and extracts the horizontal coordinate.

        **Returns:**

        **`int`**

        **Example:**

        ```python
        x = Mouse().x
        ```
        """
        return self._execute_query(_GetX())

    @property
    def y(self) -> int:
        """
        **`Mouse().y`:** Gets the current Y coordinate of the pointer.

        **Description:**

        Reads the system's pointer position and extracts the vertical coordinate.

        **Returns:**

        **`int`**

        **Example:**

        ```python
        y = Mouse().y
        ```
        """
        return self._execute_query(_GetY())

    def pixel_color(self, format: ColorFormat = "rgb") -> PixelColor:
        """
        **`Mouse().pixel_color()`:** Gets the color of the pixel currently under the pointer.

        **Description:**

        Takes a micro-screenshot of the pixel under the pointer and returns its RGB or hexadecimal color.

        **Arguments:**

        - **`format` (`ColorFormat`):** Valid options: `"rgb"`, `"hexadecimal"`. Matching is case-insensitive.

        **Returns:**

        **`PixelColor`**

        **Example:**

        ```python
        pixel_color = Mouse().pixel_color(format = "rgb")
        ```
        """
        return self._execute_query(_GetPixelColor(format = format))

    def pixel_matches_color(
        self, expected_color: Union[PixelColor, Iterable[PixelColor]], tolerance: float = 0.9
    ) -> bool:
        """
        **`Mouse().pixel_matches_color()`:** Checks whether the pixel under the pointer matches a color.

        **Description:**

        Compares the pixel under the pointer with the expected color using the specified tolerance.

        **Arguments:**

        - **`expected_color` (`Union[PixelColor, Iterable[PixelColor]]`)**
        - **`tolerance` (`float`):** Must be ≥ 0 and ≤ 1.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        matches = Mouse().pixel_matches_color(expected_color = (255, 255, 255), tolerance = 0.9)
        ```
        """
        return self._execute_query(
            _PixelMatchesColor(expected_color = expected_color, tolerance = tolerance)
        )

    def on_screen(
        self, region: Optional[tuple[int, int, int, int]] = None, monitor_index: int = 0
    ) -> bool:
        """
        **`Mouse().on_screen()`:** Checks whether the pointer is within a screen or region.

        **Description:**

        Verifies that the current pointer coordinates fall inside the designated screen or region. `region` uses the same absolute coordinates as the pointer, and `monitor_index` is ignored when it is given.

        **Arguments:**

        - **`region` (`Optional[tuple[int, int, int, int]]`):** Format: (left, top, right, bottom).
        - **`monitor_index` (`int`):** Must be ≥ 0.

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        is_pointer_on_screen = Mouse().on_screen(region = (250, 250, 500, 500), monitor_index = 0)
        ```
        """
        return self._execute_query(_IsOnScreen(region = region, monitor_index = monitor_index))