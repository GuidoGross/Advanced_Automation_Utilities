from ._highlight_rectangles import _hide_highlights_for_capture
from .._windows_backend_utilities import _ensure_windows, _ensure_dpi_aware

_ensure_windows()

from pathlib import Path
lazy import mss
lazy import numpy
lazy import cv2

def _take_screenshot(region = None, monitor_index = 0, save_path = None):
    _ensure_dpi_aware()
    with _hide_highlights_for_capture():
        with mss.MSS() as screen_capture_tool:
            if region is None: screen = screen_capture_tool.monitors[monitor_index]
            else:
                left, top, right, bottom = region
                screen = {
                    "left": int(left),
                    "top": int(top),
                    "width": int(right - left),
                    "height": int(bottom - top)
                }
            screenshot = screen_capture_tool.grab(screen)
    if save_path is not None:
        image = cv2.cvtColor(numpy.array(screenshot), cv2.COLOR_BGRA2BGR)
        is_encoded, encoded_image = cv2.imencode(Path(save_path).suffix, image)
        if not is_encoded:
            raise OSError(f"Could not encode the screenshot for \"{save_path}\".")
        Path(save_path).write_bytes(encoded_image)
    return screenshot

def _adjust_coordinates_for_region(x, y, region, monitor_index = 0):
    if region is not None:
        x += region[0]
        y += region[1]
    elif monitor_index != 0:
        with mss.MSS() as screen_capture_tool:
            monitor = screen_capture_tool.monitors[monitor_index]
            x += monitor["left"]
            y += monitor["top"]
    return int(x), int(y)