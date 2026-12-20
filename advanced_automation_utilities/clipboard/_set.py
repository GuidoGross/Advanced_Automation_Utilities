from ._clipboard_action import _ClipboardAction
from ._clipboard_snapshot import _ClipboardSnapshot
from ..backend.windows.clipboard._clipboard import _set_clipboard_content, _set_clipboard_formats

class _SetContent(_ClipboardAction):
    def __init__(self, content, format):
        self.content = content
        self.format = format
        if isinstance(self.content, _ClipboardSnapshot):
            if self.format is not None:
                raise ValueError("A clipboard snapshot cannot have a format.")
            if not self.content._data:
                raise ValueError("The clipboard snapshot contains no restorable formats.")

    def execute(self):
        if isinstance(self.content, _ClipboardSnapshot): _set_clipboard_formats(self.content._data)
        else: _set_clipboard_content(self.content, self.format)