from ._screen_action import _ScreenAction
from ..backend.windows.screen._screen import _get_screen_resolution

class _GetWidth(_ScreenAction):
    def execute(self): return _get_screen_resolution()[0]