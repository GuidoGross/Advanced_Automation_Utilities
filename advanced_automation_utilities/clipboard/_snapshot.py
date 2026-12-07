from ._clipboard_snapshot import _ClipboardSnapshot
from ._clipboard_action import _ClipboardAction
from ..backend.windows.clipboard._clipboard import _get_clipboard_snapshot

class _GetSnapshot(_ClipboardAction):
    def execute(self): return _ClipboardSnapshot(data = _get_clipboard_snapshot())