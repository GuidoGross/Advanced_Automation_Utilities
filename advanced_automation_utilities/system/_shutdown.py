from ._system_action import _SystemAction
from .._utilities import _validate_between_range
from ..backend.windows.system._power import _shutdown

class _Shutdown(_SystemAction):
    def __init__(self, delay = 0):
        self.delay = delay
        _validate_between_range(delay = delay)

    def execute(self): _shutdown(self.delay)