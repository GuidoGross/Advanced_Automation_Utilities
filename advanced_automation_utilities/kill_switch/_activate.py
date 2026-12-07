from ._kill_switch_action import _KillSwitchAction
from .._kill_switch_event import KILL_SWITCH_EVENT
from ..backend.windows.kill_switch._kill_switch import _enable_kill_switch

class _Activate(_KillSwitchAction):
    def __init__(self, *keys):
        self.keys = list(keys)

    def execute(self):
        KILL_SWITCH_EVENT.clear()
        _enable_kill_switch(self.keys)