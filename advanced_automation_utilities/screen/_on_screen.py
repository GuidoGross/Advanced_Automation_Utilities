from ._screen_action import _ScreenAction
from .._utilities import _validate_region, _validate_between_range
lazy import mss

class _IsOnScreen(_ScreenAction):
    def __init__(self, x, y, region = None, monitor_index = 0):
        self.x = x
        self.y = y
        self.region = region
        self.monitor_index = monitor_index
        _validate_region(self.region)
        _validate_between_range(monitor_index = self.monitor_index)

    def execute(self):
        left, top, right, bottom = self.region or self._get_monitor_bounds()
        return left <= self.x < right and top <= self.y < bottom

    def _get_monitor_bounds(self):
        with mss.MSS() as screen_capture_tool: monitor = screen_capture_tool.monitors[self.monitor_index]
        left, top = monitor["left"], monitor["top"]
        return left, top, left + monitor["width"], top + monitor["height"]