from ._process_action import _ProcessAction
from ..backend.windows.process._process import _start_process

class _Start(_ProcessAction):
    def __init__(self, executable_path):
        self.executable_path = executable_path

    def execute(self):
        _start_process(self.executable_path)