from ._power_action import _PowerAction
from ..backend.windows.power._power import _sign_out

class _SignOut(_PowerAction):
    def execute(self):
        _sign_out()