from ._file_action import _FileAction
from ..backend.windows.file._file import _open_file

class _Open(_FileAction):
    def __init__(self, path):
        self.path = path

    def execute(self):
        _open_file(self.path)