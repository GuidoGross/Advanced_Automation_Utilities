from ._screen_action import _ScreenAction
from .._utilities import _validate_region, _validate_between_range
from ..backend.windows.screen._screen_capture import _adjust_coordinates_for_region
from ..backend.windows.screen._highlight_rectangles import _highlight_rectangles
from ..backend.windows.screen._text_recognition import _run_ocr_on_region

class _LocateText(_ScreenAction):
    def __init__(
        self,
        text,
        region = None,
        monitor_index = 0,
        exact_match = False,
        match_limit = 1,
        highlight_matches = False
    ):
        self.text = text
        self.region = region
        self.monitor_index = monitor_index
        self.exact_match = exact_match
        self.match_limit = match_limit
        self.highlight_matches = highlight_matches
        if not self.text.strip():
            raise ValueError("Text cannot be empty.")
        _validate_region(self.region)
        _validate_between_range(monitor_index = self.monitor_index)
        _validate_between_range(1, match_limit = self.match_limit)

    def execute(self):
        matches = []
        rectangles = []
        for line in _run_ocr_on_region(self.region, self.monitor_index).lines:
            words = self._find_matching_words(line)
            if not words: continue
            left, top, right, bottom = self._get_bounds(words)
            matches.append(self._adjust_coordinates((left + right) / 2, (top + bottom) / 2))
            if self.highlight_matches:
                rectangles.append(
                    (*self._adjust_coordinates(left, top), *self._adjust_coordinates(right, bottom))
                )
            if len(matches) == self.match_limit: break
        if self.highlight_matches: _highlight_rectangles(rectangles)
        if self.match_limit == 1: return matches[0] if matches else (None, None)
        return matches

    def _find_matching_words(self, line):
        if self.exact_match: return list(line.words) if line.text == self.text else []
        search_text = self.text.lower()
        if search_text not in line.text.lower(): return []
        return [
            word for word in line.words
            if word.text.lower() in search_text or search_text in word.text.lower()
        ]

    def _get_bounds(self, words):
        rectangles = [word.bounding_rect for word in words]
        return (
            min(rectangle.x for rectangle in rectangles),
            min(rectangle.y for rectangle in rectangles),
            max(rectangle.x + rectangle.width for rectangle in rectangles),
            max(rectangle.y + rectangle.height for rectangle in rectangles)
        )

    def _adjust_coordinates(self, x, y):
        return _adjust_coordinates_for_region(x, y, self.region, self.monitor_index)