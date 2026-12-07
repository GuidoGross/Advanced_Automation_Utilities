from ..screen import Screen
from ._coordinates import _GetCoordinates
from ._mouse_action import _MouseAction

class _IsOnScreen(_MouseAction):
    def __init__(self, region, monitor_index):
        self.region = region
        self.monitor_index = monitor_index

    def execute(self):
        x, y = _GetCoordinates().execute()
        return Screen().on_screen(x, y, region = self.region, monitor_index = self.monitor_index)