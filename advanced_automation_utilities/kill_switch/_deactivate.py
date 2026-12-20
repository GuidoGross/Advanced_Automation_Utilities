from ._kill_switch_action import _KillSwitchAction
from .._kill_switch_event import _KILL_SWITCH_EVENT
from ..backend.windows.kill_switch._kill_switch import _disable_kill_switch

class _Deactivate(_KillSwitchAction):
    def execute(self):
        _KILL_SWITCH_EVENT.clear()
        _disable_kill_switch()