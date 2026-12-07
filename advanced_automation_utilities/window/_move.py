from ._window_action import _WindowAction
from ..backend.windows.window._window import _move_window

class _Move(_WindowAction):
    def __init__(self, window_title, x, y):
        self.window_title = window_title
        self.x = x
        self.y = y

    def execute(self): _move_window(self.window_title, self.x, self.y)