from ._kill_switch_action import _KillSwitchAction
from .._utilities import _validate_key
from .._kill_switch_event import _KILL_SWITCH_EVENT
from ..backend.windows.kill_switch._kill_switch import _enable_kill_switch

class _Activate(_KillSwitchAction):
    def __init__(self, *keys):
        for key in keys: _validate_key(key)
        self.keys = keys

    def execute(self):
        _KILL_SWITCH_EVENT.clear()
        _enable_kill_switch(self.keys)