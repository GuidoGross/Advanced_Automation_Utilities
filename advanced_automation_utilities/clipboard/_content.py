from ._clipboard_action import _ClipboardAction
from ..backend.windows.clipboard._clipboard import _get_clipboard_content

class _GetContent(_ClipboardAction):
    def __init__(self, format):
        self.format = format

    def execute(self):
        return _get_clipboard_content(self.format)