from ._system_action import _SystemAction
from ..backend.windows.system._power import _sleep

class _Sleep(_SystemAction):
    def execute(self): _sleep()