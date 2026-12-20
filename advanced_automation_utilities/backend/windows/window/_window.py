from .._windows_backend_utilities import _ensure_windows, _ensure_dpi_aware

_ensure_windows()

from ....exceptions import WindowNotFoundError
from ctypes import wintypes
import ctypes

_WINDOW_MESSAGE_CLOSE = 0x0010
_INSERT_AT_TOP = 0
_KEEP_WINDOW_SIZE = 0x0001
_KEEP_WINDOW_POSITION = 0x0002
_MINIMIZE_WINDOW = 6
_MAXIMIZE_WINDOW = 3
_RESTORE_WINDOW = 9
_ENUM_WINDOWS_CALLBACK = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextLengthW.restype = ctypes.c_int
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetWindowTextW.restype = ctypes.c_int
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsWindowVisible.restype = wintypes.BOOL
_user32.GetForegroundWindow.argtypes = []
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.IsIconic.restype = wintypes.BOOL
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.ShowWindow.restype = wintypes.BOOL
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.restype = wintypes.BOOL
_user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT
]
_user32.SetWindowPos.restype = wintypes.BOOL
_user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_user32.PostMessageW.restype = wintypes.BOOL
_user32.EnumWindows.argtypes = [_ENUM_WINDOWS_CALLBACK, wintypes.LPARAM]
_user32.EnumWindows.restype = wintypes.BOOL

def _get_window_title(window_handle):
    title_length = _user32.GetWindowTextLengthW(window_handle)
    title_buffer = ctypes.create_unicode_buffer(title_length + 1)
    _user32.GetWindowTextW(window_handle, title_buffer, title_length + 1)
    return title_buffer.value

def _get_active_window_title():
    active_window = _user32.GetForegroundWindow()
    return _get_window_title(active_window) if active_window else ""

def _find_window(title):
    matching_windows = []

    def add_matching_window(window_handle, _):
        if _user32.IsWindowVisible(window_handle) and _get_window_title(window_handle) == title:
            matching_windows.append(window_handle)
        return True

    if not _user32.EnumWindows(_ENUM_WINDOWS_CALLBACK(add_matching_window), 0):
        raise OSError("Could not enumerate Windows windows.")
    if not matching_windows:
        raise WindowNotFoundError(f"Window with title \"{title}\" not found.")
    return matching_windows[0]

def _activate_window(title):
    window_handle = _find_window(title)
    if _user32.IsIconic(window_handle): _user32.ShowWindow(window_handle, _RESTORE_WINDOW)
    if not _user32.SetForegroundWindow(window_handle):
        raise OSError(f"Could not activate the window with title \"{title}\".")

def _minimize_window(title):
    window_handle = _find_window(title)
    _user32.ShowWindow(window_handle, _MINIMIZE_WINDOW)

def _maximize_window(title):
    window_handle = _find_window(title)
    _user32.ShowWindow(window_handle, _MAXIMIZE_WINDOW)

def _restore_window(title):
    window_handle = _find_window(title)
    _user32.ShowWindow(window_handle, _RESTORE_WINDOW)

def _resize_window(title, width, height):
    _ensure_dpi_aware()
    window_handle = _find_window(title)
    if not _user32.SetWindowPos(
        window_handle, _INSERT_AT_TOP, 0, 0, int(width), int(height), _KEEP_WINDOW_POSITION
    ):
        raise OSError(f"Could not resize the window with title \"{title}\".")

def _move_window(title, x, y):
    _ensure_dpi_aware()
    window_handle = _find_window(title)
    if not _user32.SetWindowPos(window_handle, _INSERT_AT_TOP, int(x), int(y), 0, 0, _KEEP_WINDOW_SIZE):
        raise OSError(f"Could not move the window with title \"{title}\".")

def _close_window(title):
    window_handle = _find_window(title)
    if not _user32.PostMessageW(window_handle, _WINDOW_MESSAGE_CLOSE, 0, 0):
        raise OSError(f"Could not close the window with title \"{title}\".")