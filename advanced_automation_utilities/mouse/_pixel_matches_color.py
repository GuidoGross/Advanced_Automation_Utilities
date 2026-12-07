from ..screen import Screen
from ._coordinates import _GetCoordinates
from ._mouse_action import _MouseAction

class _PixelMatchesColor(_MouseAction):
    def __init__(self, expected_color, tolerance):
        self.expected_color = expected_color
        self.tolerance = tolerance

    def execute(self):
        x, y = _GetCoordinates().execute()
        return Screen().pixel_matches_color(
            x = x, y = y, expected_color = self.expected_color, tolerance = self.tolerance
        )