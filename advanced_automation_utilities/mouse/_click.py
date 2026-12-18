from ._base_click import _BaseClick
from ._hold_click import _HoldClick
from ._release_click import _ReleaseClick
from ..task import _ACTIVE_TASK
from .._kill_switch_event import KILL_SWITCH_EVENT
from .._utilities import _validate_between_range, _apply_variation
from ..timing import Timing

class _Click(_BaseClick):
    def __init__(self, x = None, y = None, button = "left", clicks = 1, physics = None):
        super().__init__(x, y, button, physics)
        self.clicks = clicks
        _validate_between_range(clicks = self.clicks)

    def execute(self, stop_event = None):
        if self.clicks == 0: return
        task = _ACTIVE_TASK.get()
        self._move_if_needed(stop_event = stop_event)
        hold_click = _HoldClick(button = self.button, physics = self.physics)
        release_click = _ReleaseClick(button = self.button, physics = self.physics)
        for i in range(self.clicks):
            if (task is not None and not task._checkpoint(stop_event)) or (stop_event is not None and stop_event.is_set()) or KILL_SWITCH_EVENT.is_set():
                return
            try:
                hold_click.execute()
                if i < self.clicks - 1:
                    click_duration = self.physics.click_duration
                    if self.physics.click_duration_variation > 0:
                        click_duration = _apply_variation(
                            click_duration, self.physics.click_duration_variation
                        )
                    Timing().wait(click_duration)
            finally: release_click.execute()