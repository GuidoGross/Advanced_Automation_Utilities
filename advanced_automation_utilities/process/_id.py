from ._process_action import _ProcessAction
from ..backend.windows.process._process import _get_process_id

class _GetId(_ProcessAction):
    def __init__(self, process):
        self.process = process

    def execute(self):
        return _get_process_id(self.process)