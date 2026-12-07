from ..screen import Screen
from ._coordinates import _GetCoordinates
from ._mouse_action import _MouseAction

class _GetPixelColor(_MouseAction):
    def __init__(self, format):
        self.format = format

    def execute(self):
        x, y = _GetCoordinates().execute()
        return Screen().pixel_color(x, y, format = self.format)