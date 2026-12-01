from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from ._screen_capture import _take_screenshot, _adjust_coordinates_for_region
lazy import numpy
lazy import cv2

def _locate_image(image_path, confidence, limit, region, monitor_index):
    with open(image_path, "rb") as file: image_array = numpy.frombuffer(file.read(), numpy.uint8)
    template = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if template is None:
        raise ValueError(f"Failed to read image at \"{image_path}\". Ensure it is a valid image file.")
    screenshot = _take_screenshot(region, monitor_index)
    image = numpy.array(screenshot)
    image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    result = cv2.matchTemplate(image, template, cv2.TM_CCOEFF_NORMED)
    height, width = template.shape[:2]
    if limit == 1:
        _, maximum_value, _, maximum_location = cv2.minMaxLoc(result)
        if maximum_value >= confidence:
            x = maximum_location[0] + width / 2
            y = maximum_location[1] + height / 2
            return _adjust_coordinates_for_region(x, y, region, monitor_index)
        return None, None
    else:
        locations = numpy.where(result >= confidence)
        locations = list(zip(*locations[::-1]))
        matches = []
        for location in locations:
            x = location[0] + width / 2
            y = location[1] + height / 2
            matches.append(_adjust_coordinates_for_region(x, y, region, monitor_index))
            if limit > 0 and len(matches) >= limit: break
        return matches