from .._windows_backend_utilities import _ensure_windows, _ensure_dpi_aware

_ensure_windows()

from ...._utilities import _validate_between_range
import ctypes
import ctypes.wintypes
lazy import mss

_SPI_GETWORKAREA = 48

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error = True)

def _get_screen_resolution():
    _ensure_dpi_aware()
    with mss.MSS() as screen_capture_tool:
        monitor = screen_capture_tool.monitors[1]
        return monitor["width"], monitor["height"]

def _get_pixel_color(x, y):
    _ensure_dpi_aware()
    with mss.MSS() as screen_capture_tool:
        virtual = screen_capture_tool.monitors[0]
        _validate_between_range(virtual["left"], virtual["left"] + virtual["width"] - 1, x = x)
        _validate_between_range(virtual["top"], virtual["top"] + virtual["height"] - 1, y = y)
    device_context = _user32.GetDC(0)
    color = _gdi32.GetPixel(device_context, x, y)
    _user32.ReleaseDC(0, device_context)
    r = color & 0xFF
    g = (color >> 8) & 0xFF
    b = (color >> 16) & 0xFF
    return (r, g, b)

def _get_work_area():
    _ensure_dpi_aware()
    rectangle = ctypes.wintypes.RECT()
    _user32.SystemParametersInfoW(_SPI_GETWORKAREA, 0, ctypes.byref(rectangle), 0)
    return rectangle.left, rectangle.top, rectangle.right, rectangle.bottom