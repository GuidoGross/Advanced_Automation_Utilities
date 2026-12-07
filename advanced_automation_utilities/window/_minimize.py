from ._window_action import _WindowAction
from ..backend.windows.window._window import _minimize_window

class _Minimize(_WindowAction):
    def __init__(self, window_title):
        self.window_title = window_title

    def execute(self):
        _minimize_window(self.window_title)