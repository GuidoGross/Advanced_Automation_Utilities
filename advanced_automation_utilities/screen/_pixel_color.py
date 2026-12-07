from ._screen_action import _ScreenAction
from ..backend.windows.screen._screen import _get_pixel_color
from .._utilities import _validate_options
from .._typing import ColorFormat
from typing import Union

class _GetPixelColorAt(_ScreenAction):
    def __init__(self, x, y, format: ColorFormat = "rgb"):
        self.x = x
        self.y = y
        self.format = format

    def execute(self) -> Union[tuple[int, int, int], str]:
        _validate_options(self.format.lower(), ["rgb", "hexadecimal"], "color format")
        rgb_color = _get_pixel_color(self.x, self.y)
        hexadecimal_color = "#{:02x}{:02x}{:02x}".format(rgb_color[0], rgb_color[1], rgb_color[2])
        match self.format.lower():
            case "rgb": return rgb_color
            case "hexadecimal": return hexadecimal_color