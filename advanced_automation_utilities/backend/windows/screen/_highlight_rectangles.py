from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

from contextlib import ExitStack, contextmanager
import ctypes
import ctypes.wintypes
import threading
import tkinter

_BLINK_DURATION_MILLISECONDS = 1_000
_BLINK_INTERVAL_MILLISECONDS = 100
_FIXED_DURATION_MILLISECONDS = 1_500
_RECTANGLE_WIDTH = 3
_HIGHLIGHT_COLOR = "#00ff00"
_TRANSPARENT_COLOR = "#ff00ff"
_EXTENDED_WINDOW_STYLE_INDEX = -20
_TRANSPARENT_WINDOW_STYLE = 0x00000020
_TOOL_WINDOW_STYLE = 0x00000080
_LAYERED_WINDOW_STYLE = 0x00080000
_NO_ACTIVATE_WINDOW_STYLE = 0x08000000
_HIDE_WINDOW = 0
_SHOW_WINDOW_WITHOUT_ACTIVATING = 4
_ACTIVE_HIGHLIGHT_WINDOWS = set()
_HIGHLIGHT_WINDOWS_LOCK = threading.RLock()

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_get_window_long = _user32.GetWindowLongW
_get_window_long.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
_get_window_long.restype = ctypes.c_long
_set_window_long = _user32.SetWindowLongW
_set_window_long.argtypes = [ctypes.wintypes.HWND, ctypes.c_int, ctypes.c_long]
_set_window_long.restype = ctypes.c_long
_show_window = _user32.ShowWindow
_show_window.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
_show_window.restype = ctypes.wintypes.BOOL

def _highlight_rectangles(rectangles):
    if not rectangles: return
    thread = threading.Thread(
        target = _show_highlight_rectangles, args = (tuple(rectangles),), daemon = True
    )
    thread.start()

def _show_highlight_rectangles(rectangles):
    left = min(rectangle[0] for rectangle in rectangles)
    top = min(rectangle[1] for rectangle in rectangles)
    right = max(rectangle[2] for rectangle in rectangles)
    bottom = max(rectangle[3] for rectangle in rectangles)
    root = tkinter.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.wm_attributes("-transparentcolor", _TRANSPARENT_COLOR)
    root.configure(background = _TRANSPARENT_COLOR)
    root.geometry(f"{right - left}x{bottom - top}{left:+d}{top:+d}")
    canvas = tkinter.Canvas(root, background = _TRANSPARENT_COLOR, borderwidth = 0, highlightthickness = 0)
    canvas.pack(fill = "both", expand = True)
    rectangle_ids = [
        canvas.create_rectangle(
            match_left - left,
            match_top - top,
            match_right - left,
            match_bottom - top,
            outline = _HIGHLIGHT_COLOR,
            fill = "",
            width = _RECTANGLE_WIDTH
        )
        for match_left, match_top, match_right, match_bottom in rectangles
    ]
    root.update_idletasks()
    window_handle = int(root.wm_frame(), 0)
    _set_window_click_through(window_handle)
    blink_count = 0

    def finish():
        root.quit()

    def blink():
        nonlocal blink_count
        blink_count += 1
        if blink_count * _BLINK_INTERVAL_MILLISECONDS >= _BLINK_DURATION_MILLISECONDS:
            for rectangle_id in rectangle_ids: canvas.itemconfigure(rectangle_id, state = "normal")
            root.after(_FIXED_DURATION_MILLISECONDS, finish)
            return
        state = "hidden" if blink_count % 2 else "normal"
        for rectangle_id in rectangle_ids: canvas.itemconfigure(rectangle_id, state = state)
        root.after(_BLINK_INTERVAL_MILLISECONDS, blink)

    root.after(_BLINK_INTERVAL_MILLISECONDS, blink)
    with ExitStack() as cleanup:
        cleanup.callback(_close_highlight_window, window_handle, root)
        with _HIGHLIGHT_WINDOWS_LOCK:
            _ACTIVE_HIGHLIGHT_WINDOWS.add(window_handle)
            root.deiconify()
        root.mainloop()

def _close_highlight_window(window_handle, root):
    with _HIGHLIGHT_WINDOWS_LOCK:
        _ACTIVE_HIGHLIGHT_WINDOWS.discard(window_handle)
        root.destroy()

@contextmanager
def _hide_highlights_for_capture():
    with _HIGHLIGHT_WINDOWS_LOCK:
        window_handles = tuple(_ACTIVE_HIGHLIGHT_WINDOWS)
        for window_handle in window_handles: _show_window(window_handle, _HIDE_WINDOW)
        try: yield
        finally:
            for window_handle in window_handles:
                _show_window(window_handle, _SHOW_WINDOW_WITHOUT_ACTIVATING)

def _set_window_click_through(window_handle):
    ctypes.set_last_error(0)
    extended_style = _get_window_long(window_handle, _EXTENDED_WINDOW_STYLE_INDEX)
    last_error = ctypes.get_last_error()
    if extended_style == 0 and last_error:
        raise ctypes.WinError(last_error)
    new_extended_style = (
        extended_style
        | _TRANSPARENT_WINDOW_STYLE
        | _TOOL_WINDOW_STYLE
        | _LAYERED_WINDOW_STYLE
        | _NO_ACTIVATE_WINDOW_STYLE
    )
    ctypes.set_last_error(0)
    previous_style = _set_window_long(window_handle, _EXTENDED_WINDOW_STYLE_INDEX, new_extended_style)
    last_error = ctypes.get_last_error()
    if previous_style == 0 and last_error: raise ctypes.WinError(last_error)