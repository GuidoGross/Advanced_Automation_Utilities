from ._coordinates import _GetCoordinates
from ._mouse_action import _MouseAction

class _GetY(_MouseAction):
    def execute(self): return _GetCoordinates().execute()[1]