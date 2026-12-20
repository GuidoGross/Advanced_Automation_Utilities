from ._window_action import _WindowAction
from ..backend.windows.window._window import _get_active_window_title

class _GetActiveWindowTitle(_WindowAction):
    def execute(self): return _get_active_window_title()