from ._base_click import _BaseClick
from ._hold_click import _HoldClick
from ._release_click import _ReleaseClick
from .._utilities import _validate_between_range, _apply_variation
from ..task import _should_stop
from ..timing import Timing

class _Click(_BaseClick):
    def __init__(self, x = None, y = None, button = "left", clicks = 1, physics = None):
        super().__init__(x, y, button, physics)
        self.clicks = clicks
        _validate_between_range(clicks = self.clicks)

    def execute(self, stop_event = None):
        if self.clicks == 0: return
        self._move_if_needed(stop_event = stop_event)
        hold_click = _HoldClick(button = self.button, physics = self.physics)
        release_click = _ReleaseClick(button = self.button, physics = self.physics)
        for click_index in range(self.clicks):
            if _should_stop(stop_event): return
            try:
                hold_click.execute()
                if click_index < self.clicks - 1:
                    Timing().wait(_apply_variation(
                        self.physics.click_duration, self.physics.click_duration_variation
                    ))
            finally: release_click.execute()