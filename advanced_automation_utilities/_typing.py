from typing import Literal, Union

MouseButton = Literal["left", "right", "middle"]
ScrollDirection = Literal["up", "down", "left", "right"]
ColorFormat = Literal["rgb", "hexadecimal"]
PixelColor = Union[tuple[int, int, int], str]
SystemSound = Literal["info", "warning", "error", "question", "ok"]