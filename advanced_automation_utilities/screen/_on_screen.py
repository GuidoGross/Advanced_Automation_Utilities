from ._screen_action import _ScreenAction
from .._utilities import _validate_between_range, _validate_region
from typing import Optional
lazy import mss

class _IsOnScreen(_ScreenAction):
    def __init__(
        self,
        x,
        y,
        region: Optional[tuple[int, int, int, int]] = None,
        monitor_index: int = 0
    ):
        self.x = x
        self.y = y
        self.region = region
        self.monitor_index = monitor_index

    def execute(self):
        if self.region is not None: _validate_region(self.region)
        _validate_between_range(monitor_index = self.monitor_index)
        with mss.MSS() as screen_capture_tool:
            monitor = screen_capture_tool.monitors[self.monitor_index]
            if self.region is not None:
                left = monitor["left"] + self.region[0]
                top = monitor["top"] + self.region[1]
                width = self.region[2] - self.region[0]
                height = self.region[3] - self.region[1]
            else:
                left = monitor["left"]
                top = monitor["top"]
                width = monitor["width"]
                height = monitor["height"]
        return left <= self.x < left + width and top <= self.y < top + height