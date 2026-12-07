from ._clipboard_action import _ClipboardAction
from ..backend.windows.clipboard._clipboard import _get_clipboard_formats

class _GetFormats(_ClipboardAction):
    def execute(self): return _get_clipboard_formats()