from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import ctypes
import ctypes.wintypes
import tkinter

_BLINK_DURATION_MS = 1000
_BLINK_INTERVAL_MS = 100
_FIXED_DURATION_MS = 1500
_RECTANGLE_WIDTH = 3
_HIGHLIGHT_COLOR = "#ff0000"
_TRANSPARENT_COLOR = "#ff00ff"
_GWL_EXSTYLE = -20
_WS_EX_TRANSPARENT = 0x00000020
_WS_EX_TOOLWINDOW = 0x00000080
_WS_EX_LAYERED = 0x00080000
_WS_EX_NOACTIVATE = 0x08000000

_user32 = ctypes.WinDLL("user32", use_last_error = True)
_get_window_long = _user32.GetWindowLongW
_get_window_long.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
_get_window_long.restype = ctypes.c_long
_set_window_long = _user32.SetWindowLongW
_set_window_long.argtypes = [ctypes.wintypes.HWND, ctypes.c_int, ctypes.c_long]
_set_window_long.restype = ctypes.c_long

def _highlight_rectangles(rectangles):
    if not rectangles: return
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
    canvas = tkinter.Canvas(
        root, background = _TRANSPARENT_COLOR, borderwidth = 0, highlightthickness = 0
    )
    canvas.pack(fill = "both", expand = True)
    rectangle_ids = [
        canvas.create_rectangle(
            match_left - left,
            match_top - top,
            match_right - left,
            match_bottom - top,
            outline = _HIGHLIGHT_COLOR,
            width = _RECTANGLE_WIDTH
        )
        for match_left, match_top, match_right, match_bottom in rectangles
    ]
    root.update_idletasks()
    _set_window_click_through(root.winfo_id())
    root.deiconify()
    destroyed = False
    blink_count = 0

    def finish():
        nonlocal destroyed
        destroyed = True
        root.destroy()

    def blink():
        nonlocal blink_count
        blink_count += 1
        if blink_count * _BLINK_INTERVAL_MS >= _BLINK_DURATION_MS:
            for rectangle_id in rectangle_ids: canvas.itemconfigure(rectangle_id, state = "normal")
            root.after(_FIXED_DURATION_MS, finish)
            return
        state = "hidden" if blink_count % 2 else "normal"
        for rectangle_id in rectangle_ids: canvas.itemconfigure(rectangle_id, state = state)
        root.after(_BLINK_INTERVAL_MS, blink)

    root.after(_BLINK_INTERVAL_MS, blink)
    try: root.mainloop()
    finally:
        if not destroyed: root.destroy()

def _set_window_click_through(window_handle):
    ctypes.set_last_error(0)
    extended_style = _get_window_long(window_handle, _GWL_EXSTYLE)
    last_error = ctypes.get_last_error()
    if extended_style == 0 and last_error:
        raise ctypes.WinError(last_error)
    new_extended_style = (
        extended_style | _WS_EX_TRANSPARENT | _WS_EX_TOOLWINDOW | _WS_EX_LAYERED | _WS_EX_NOACTIVATE
    )
    ctypes.set_last_error(0)
    previous_style = _set_window_long(window_handle, _GWL_EXSTYLE, new_extended_style)
    last_error = ctypes.get_last_error()
    if previous_style == 0 and last_error: raise ctypes.WinError(last_error)