from ._power_action import _PowerAction
from ..backend.windows.power._power import _lock_screen

class _LockScreen(_PowerAction):
    def execute(self):
        _lock_screen()