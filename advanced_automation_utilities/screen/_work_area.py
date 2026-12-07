from ._screen_action import _ScreenAction
from ..backend.windows.screen._screen import _get_work_area

class _GetWorkAreaBounds(_ScreenAction):
    def execute(self): return _get_work_area()