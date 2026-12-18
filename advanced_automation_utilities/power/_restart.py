from ._power_action import _PowerAction
from ..backend.windows.power._power import _restart
from .._utilities import _validate_between_range

class _Restart(_PowerAction):
    def __init__(self, delay = 0):
        _validate_between_range(delay = delay)
        self.delay = delay

    def execute(self): _restart(self.delay)