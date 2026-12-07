from ._power_action import _PowerAction
from ..backend.windows.power._power import _sleep

class _Sleep(_PowerAction):
    def execute(self):
        _sleep()