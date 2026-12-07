from ._window_action import _WindowAction
from ..backend.windows.window._window import _activate_window

class _Activate(_WindowAction):
    def __init__(self, window_title):
        self.window_title = window_title

    def execute(self):
        _activate_window(self.window_title)