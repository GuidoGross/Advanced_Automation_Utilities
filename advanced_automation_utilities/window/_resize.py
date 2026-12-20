from ._window_action import _WindowAction
from .._utilities import _validate_between_range
from ..backend.windows.window._window import _resize_window

class _Resize(_WindowAction):
    def __init__(self, window_title, width, height):
        self.window_title = window_title
        self.width = width
        self.height = height
        _validate_between_range(1, width = self.width, height = self.height)

    def execute(self): _resize_window(self.window_title, self.width, self.height)