from ._process_action import _ProcessAction
from ..backend.windows.process._process import _is_process_running

class _IsRunning(_ProcessAction):
    def __init__(self, process):
        self.process = process

    def execute(self):
        return _is_process_running(self.process)