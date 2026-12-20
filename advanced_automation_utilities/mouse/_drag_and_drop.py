from ._mouse_action import _MouseAction
from ._move import _Move
from ._hold_click import _HoldClick
from ._release_click import _ReleaseClick
from .._utilities import _validate_options
from ..task import _should_stop
from ..timing import Timing

class _DragAndDrop(_MouseAction):
    _PAUSE_DURATION_SECONDS = 0.2

    def __init__(self, start_x, start_y, end_x, end_y, button = "left", physics = None):
        super().__init__(physics = physics)
        self.start_x = start_x
        self.start_y = start_y
        self.end_x = end_x
        self.end_y = end_y
        self.button = button.lower()
        _validate_options(self.button, ["left", "right", "middle"], "mouse button")

    def execute(self, stop_event = None):
        timing = Timing()
        _Move(self.start_x, self.start_y, self.physics).execute(stop_event = stop_event)
        if _should_stop(stop_event): return
        _HoldClick(self.start_x, self.start_y, self.button, self.physics).execute()
        try:
            timing.wait(self._PAUSE_DURATION_SECONDS)
            if _should_stop(stop_event):
                return
            _Move(self.end_x, self.end_y, self.physics).execute(stop_event = stop_event)
            if _should_stop(stop_event):
                return
            timing.wait(self._PAUSE_DURATION_SECONDS)
        finally: _ReleaseClick(self.end_x, self.end_y, self.button, self.physics).execute()