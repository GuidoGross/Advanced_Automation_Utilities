from ._screen_action import _ScreenAction
from ._pixel_color import _GetPixelColorAt
from .._utilities import _validate_between_range
from typing import Union

class _PixelMatchesColor(_ScreenAction):
    def __init__(self, x, y, expected_color: Union[tuple[int, int, int], str], tolerance = 0.9):
        self.x = x
        self.y = y
        self.expected_color = expected_color
        self.tolerance = tolerance

    def execute(self):
        _validate_between_range(0, 1, tolerance = self.tolerance)
        expected_color = self.expected_color
        if isinstance(expected_color, str):
            expected_color = expected_color.lstrip("#")
            expected_color = tuple(int(expected_color[i:i + 2], 16) for i in (0, 2, 4))
        actual_color = _GetPixelColorAt(self.x, self.y, format = "rgb").execute()
        tolerance_value = (1 - self.tolerance) * 255
        return all(
            abs(actual - expected) <= tolerance_value
            for actual, expected in zip(actual_color, expected_color)
        )