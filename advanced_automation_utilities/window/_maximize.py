from ._window_action import _WindowAction
from ..backend.windows.window._window import _maximize_window

class _Maximize(_WindowAction):
    def __init__(self, window_title):
        self.window_title = window_title

    def execute(self):
        _maximize_window(self.window_title)