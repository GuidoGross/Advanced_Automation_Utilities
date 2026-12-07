from ._window_action import _WindowAction
from ..backend.windows.window._window import _close_window

class _Close(_WindowAction):
    def __init__(self, window_title):
        self.window_title = window_title

    def execute(self):
        _close_window(self.window_title)