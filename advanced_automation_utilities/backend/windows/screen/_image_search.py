from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ._screen_capture import _take_screenshot, _adjust_coordinates_for_region
from ._highlight_rectangles import _highlight_rectangles
lazy import numpy
lazy import cv2

def _locate_image(image_path, confidence, match_limit, region, monitor_index, highlight_matches = False):
    with open(image_path, "rb") as file: image_array = numpy.frombuffer(file.read(), numpy.uint8)
    template = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if template is None:
        raise ValueError(f"Failed to read image at \"{image_path}\". Ensure it is a valid image file.")
    screenshot = _take_screenshot(region, monitor_index)
    image = numpy.array(screenshot)
    image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    result = cv2.matchTemplate(image, template, cv2.TM_CCOEFF_NORMED)
    height, width = template.shape[:2]
    if match_limit == 1:
        _, maximum_value, _, maximum_location = cv2.minMaxLoc(result)
        if maximum_value >= confidence:
            x = maximum_location[0] + width / 2
            y = maximum_location[1] + height / 2
            if highlight_matches:
                _highlight_rectangles([_get_match_rectangle(
                    maximum_location, width, height, region, monitor_index
                )])
            return _adjust_coordinates_for_region(x, y, region, monitor_index)
        return None, None
    else:
        locations = numpy.where(result >= confidence)
        locations = list(zip(*locations[::-1]))
        matches = []
        rectangles = []
        for location in locations:
            x = location[0] + width / 2
            y = location[1] + height / 2
            matches.append(_adjust_coordinates_for_region(x, y, region, monitor_index))
            if highlight_matches:
                rectangles.append(_get_match_rectangle(location, width, height, region, monitor_index))
            if match_limit > 0 and len(matches) >= match_limit: break
        if rectangles: _highlight_rectangles(rectangles)
        return matches

def _get_match_rectangle(location, width, height, region, monitor_index):
    left, top = _adjust_coordinates_for_region(location[0], location[1], region, monitor_index)
    right, bottom = _adjust_coordinates_for_region(
        location[0] + width, location[1] + height, region, monitor_index
    )
    return left, top, right, bottom