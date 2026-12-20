from ._screen_action import _ScreenAction
from .._utilities import _validate_region, _validate_file_exists, _validate_between_range
from ..backend.windows.screen._image_search import _locate_image

class _LocateImage(_ScreenAction):
    def __init__(
        self,
        image_path,
        region = None,
        monitor_index = 0,
        confidence = 0.9,
        match_limit = 1,
        highlight_matches = False
    ):
        self.image_path = image_path
        self.region = region
        self.monitor_index = monitor_index
        self.confidence = confidence
        self.match_limit = match_limit
        self.highlight_matches = highlight_matches
        _validate_file_exists(self.image_path, "Image file")
        _validate_region(self.region)
        _validate_between_range(monitor_index = self.monitor_index)
        _validate_between_range(0, 1, confidence = self.confidence)
        _validate_between_range(1, match_limit = self.match_limit)

    def execute(self):
        return _locate_image(
            self.image_path,
            self.region,
            self.monitor_index,
            self.confidence,
            self.match_limit,
            self.highlight_matches
        )