from .controller import Controller
from .task import Task
from typing import Literal, Union

MouseButton = Literal["left", "right", "middle"]
"""
**`MouseButton`:** Identifies a mouse button.

**Description:**

Use `"left"`, `"right"`, or `"middle"` with click actions. Matching is case-insensitive.
"""

ScrollDirection = Literal["up", "down", "left", "right"]
"""
**`ScrollDirection`:** Specifies a scrolling direction.

**Description:**

Use `"up"`, `"down"`, `"left"`, or `"right"` with mouse scroll actions. Matching is case-insensitive.
"""

ColorFormat = Literal["rgb", "hexadecimal"]
"""
**`ColorFormat`:** Specifies the format of a pixel color.

**Description:**

Returns an RGB tuple for `"rgb"` or a hexadecimal string for `"hexadecimal"`. Matching is case-insensitive.
"""

PixelColor = Union[tuple[int, int, int], str]
"""
**`PixelColor`:** Represents a pixel color.

**Description:**

An RGB tuple of three integers or a hexadecimal string used to represent or match a pixel color.
"""

SystemSound = Literal["info", "warning", "error", "question", "ok"]
"""
**`SystemSound`:** Identifies a system sound.

**Description:**

Values accepted by `Sound.play_system_sound()`. Matching is case-insensitive.
"""

IntervalMode = Literal["from_start", "after_completion"]
"""
**`IntervalMode`:** Controls when each recurring interval starts.

**Description:**

`"from_start"` measures from each callback's start; `"after_completion"` measures from its finish. Matching is case-insensitive.
"""

__all__ = [
    "Controller",
    "Task",
    "MouseButton",
    "ScrollDirection",
    "ColorFormat",
    "PixelColor",
    "SystemSound",
    "IntervalMode"
]