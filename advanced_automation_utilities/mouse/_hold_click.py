from ._base_click import _BaseClick
from .._utilities import _apply_variation
from ..backend.windows.mouse._mouse_input import _mouse_down
from ..timing import Timing

class _HoldClick(_BaseClick):
    def execute(self):
        self._move_if_needed()
        _mouse_down(self.button)
        Timing().wait(_apply_variation(self.physics.click_duration, self.physics.click_duration_variation))