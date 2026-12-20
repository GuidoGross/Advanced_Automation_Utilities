from ._screen_action import _ScreenAction
from .._utilities import _validate_options
from ..backend.windows.screen._screen import _get_pixel_color

class _GetPixelColor(_ScreenAction):
    def __init__(self, x, y, format = "rgb"):
        self.x = x
        self.y = y
        self.format = format.lower()
        _validate_options(self.format, ["rgb", "hexadecimal"], "color format")

    def execute(self):
        rgb_color = _get_pixel_color(self.x, self.y)
        return rgb_color if self.format == "rgb" else "#{:02x}{:02x}{:02x}".format(*rgb_color)