from ._clipboard import _get_clipboard_text, _set_clipboard_text
from ._file import _open_file
from ._power import _hibernate, _lock_screen, _restart, _shutdown, _sign_out, _sleep
from ._process import _is_process_running, _kill_process
from ._window import (
    _close_window,
    _focus_window,
    _get_active_window_title,
    _move_window,
    _resize_window
)