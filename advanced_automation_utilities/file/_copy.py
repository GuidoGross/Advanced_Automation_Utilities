from ._file_action import _FileAction
from ..backend.windows.file._file import _copy_file

class _Copy(_FileAction):
    def __init__(self, path, destination, overwrite):
        self.path = path
        self.destination = destination
        self.overwrite = overwrite

    def execute(self):
        _copy_file(self.path, self.destination, self.overwrite)