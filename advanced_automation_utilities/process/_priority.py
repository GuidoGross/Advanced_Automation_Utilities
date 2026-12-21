from ._process_action import _ProcessAction
from ..backend.windows.process._process import _get_process_priority

class _GetPriority(_ProcessAction):
    def __init__(self, process):
        self.process = process

    def execute(self): return _get_process_priority(self.process)