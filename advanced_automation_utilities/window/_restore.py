from ._window_action import _WindowAction
from ..backend.windows.window._window import _restore_window

class _Restore(_WindowAction):
    def __init__(self, window_title):
        self.window_title = window_title

    def execute(self):
        _restore_window(self.window_title)