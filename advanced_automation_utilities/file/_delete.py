from ._file_action import _FileAction
from ..backend.windows.file._file import _delete_file

class _Delete(_FileAction):
    def __init__(self, path):
        self.path = path

    def execute(self):
        _delete_file(self.path)