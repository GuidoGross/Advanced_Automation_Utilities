from ._screen_action import _ScreenAction
from ._pixel_color import _GetPixelColor
from .._utilities import _validate_between_range

class _PixelMatchesColor(_ScreenAction):
    def __init__(self, x, y, expected_color, tolerance = 0.9):
        self.x = x
        self.y = y
        self.expected_colors = _normalize_colors(expected_color)
        self.tolerance = tolerance
        _validate_between_range(0, 1, tolerance = self.tolerance)

    def execute(self):
        actual_color = _GetPixelColor(self.x, self.y).execute()
        tolerance_value = (1 - self.tolerance) * 255
        return any(
            all(abs(actual - expected) <= tolerance_value for actual, expected in zip(actual_color, color))
            for color in self.expected_colors
        )

def _normalize_colors(colors):
    is_single_color = isinstance(colors, str) or (
        isinstance(colors, tuple)
        and len(colors) == 3
        and all(type(channel) is int and 0 <= channel <= 255 for channel in colors)
    )
    return [_normalize_color(color) for color in ([colors] if is_single_color else colors)]

def _normalize_color(color):
    if isinstance(color, str):
        hexadecimal_color = color.removeprefix("#")
        if len(hexadecimal_color) != 6:
            raise ValueError("Hexadecimal colors must contain exactly six digits.")
        try: color_value = int(hexadecimal_color, 16)
        except ValueError as error:
            raise ValueError("Hexadecimal colors must contain exactly six digits.") from error
        return color_value >> 16, (color_value >> 8) & 255, color_value & 255
    if isinstance(color, tuple) and len(color) == 3: return color
    raise TypeError("Colors must be hexadecimal strings or RGB tuples.")