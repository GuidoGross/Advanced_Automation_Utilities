from ._process_action import _ProcessAction
from ..backend.windows.process._process import _kill_process

class _Kill(_ProcessAction):
    def __init__(self, process, force = True):
        self.process = process
        self.force = force

    def execute(self):
        _kill_process(self.process, self.force)