from ._mouse_action import _MouseAction
from ..backend.windows.mouse._cursor import _get_cursor_position

class _GetCoordinates(_MouseAction):
    def execute(self): return _get_cursor_position()