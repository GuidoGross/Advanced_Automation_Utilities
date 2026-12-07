from ._power_action import _PowerAction
from ..backend.windows.power._power import _hibernate

class _Hibernate(_PowerAction):
    def execute(self):
        _hibernate()