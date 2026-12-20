from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ._screen_capture import _take_screenshot, _adjust_coordinates_for_region
from ._highlight_rectangles import _highlight_rectangles
lazy import numpy
lazy import cv2

def _locate_image(image_path, region, monitor_index, confidence, match_limit, highlight_matches = False):
    with open(image_path, "rb") as file: image_array = numpy.frombuffer(file.read(), numpy.uint8)
    template = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if template is None:
        raise ValueError(f"Failed to read image at \"{image_path}\". Ensure it is a valid image file.")
    image = cv2.cvtColor(numpy.array(_take_screenshot(region, monitor_index)), cv2.COLOR_BGRA2BGR)
    height, width = template.shape[:2]
    scores = cv2.matchTemplate(image, template, cv2.TM_CCOEFF_NORMED)
    locations = _find_best_locations(scores, width, height, confidence, match_limit)
    matches = [
        _adjust_coordinates_for_region(left + width / 2, top + height / 2, region, monitor_index)
        for left, top in locations
    ]
    if highlight_matches:
        _highlight_rectangles([
            (
                *_adjust_coordinates_for_region(left, top, region, monitor_index),
                *_adjust_coordinates_for_region(left + width, top + height, region, monitor_index)
            )
            for left, top in locations
        ])
    if match_limit == 1: return matches[0] if matches else (None, None)
    return matches

def _find_best_locations(scores, width, height, confidence, match_limit):
    locations = []
    while match_limit is None or len(locations) < match_limit:
        _, maximum_score, _, (left, top) = cv2.minMaxLoc(scores)
        if maximum_score < confidence: break
        locations.append((left, top))
        scores[max(0, top - height + 1):top + height, max(0, left - width + 1):left + width] = -1
    return locations