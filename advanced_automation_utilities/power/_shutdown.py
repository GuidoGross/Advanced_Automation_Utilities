from ._power_action import _PowerAction
from ..backend.windows.power._power import _shutdown

class _Shutdown(_PowerAction):
    def __init__(self, delay = 0):
        if delay < 0:
            raise ValueError("The delay cannot be negative.")
        self.delay = delay

    def execute(self): _shutdown(self.delay)