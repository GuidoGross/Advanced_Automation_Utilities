from ._file_action import _FileAction
from ..backend.windows.file._file import _create_file

class _Create(_FileAction):
    def __init__(self, path, folder, create_parents):
        self.path = path
        self.folder = folder
        self.create_parents = create_parents

    def execute(self):
        _create_file(self.path, self.folder, self.create_parents)