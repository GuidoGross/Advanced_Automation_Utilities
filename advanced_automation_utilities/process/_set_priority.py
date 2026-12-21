from ._process_action import _ProcessAction
from .._utilities import _validate_options
from ..backend.windows.process._process import _set_process_priority

class _SetPriority(_ProcessAction):
    def __init__(self, process, priority):
        self.process = process
        self.priority = priority.lower()
        _validate_options(
            self.priority,
            ["idle", "below_normal", "normal", "above_normal", "high", "realtime"],
            "process priority"
        )

    def execute(self): _set_process_priority(self.process, self.priority)