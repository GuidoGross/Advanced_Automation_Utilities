import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import Process, Timing, Window
from tui_utilities import (
    set_window_title,
    maximize_window,
    menu,
    confirm_exit,
    header,
    print,
    wait_for_key,
    success_message
)

_notepad_window_title = None

def main():
    set_window_title("Window Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Window Test",
            options = {
                "1": "Get the active window title",
                "2": "Resize a window",
                "3": "Move a window",
                "4": "Minimize a window",
                "5": "Restore a window",
                "6": "Activate a window",
                "7": "Maximize a window",
                "8": "Close a window",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_get_active_window_title()
            case "2": test_resize_window()
            case "3": test_move_window()
            case "4": test_minimize_window()
            case "5": test_restore_window()
            case "6": test_activate_window()
            case "7": test_maximize_window()
            case "8": test_close_window()
            case "E": confirm_exit()

def test_get_active_window_title():
    header("Active window title")
    window = Window()
    window_title = _get_notepad_window_title()
    window.activate(window_title = window_title)
    title = window.active_window_title
    print([("Currently focused window:", {"bold": True}), (f" {title}", {"color": "#00bfff"})])
    wait_for_key()

def test_resize_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.resize(window_title = window_title, width = 800, height = 600)
    success_message(f"Resized {window_title} to 800 by 600 pixels.")

def test_move_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.move(window_title = window_title, x = 100, y = 100)
    success_message(f"Moved {window_title} to coordinates (100, 100).")

def test_minimize_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.minimize(window_title = window_title)
    success_message(f"Minimized {window_title}.")

def test_restore_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.restore(window_title = window_title)
    success_message(f"Restored {window_title}.")

def test_activate_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.activate(window_title = window_title)
    success_message(f"Activated {window_title}.")

def test_maximize_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.maximize(window_title = window_title)
    success_message(f"Maximized {window_title}.")

def test_close_window():
    window = Window()
    window_title = _get_notepad_window_title()
    window.close(window_title = window_title)
    success_message(f"Requested closure of {window_title}.")

def _get_notepad_window_title():
    process = Process()
    window = Window()
    global _notepad_window_title
    if _notepad_window_title is not None: return _notepad_window_title
    previous_title = window.active_window_title
    process.start(executable_path = "notepad.exe")
    notepad_opened = Timing().wait_until(
        condition_function=lambda: window.active_window_title not in ("", previous_title), timeout = 10
    )
    if not notepad_opened: raise RuntimeError("Notepad did not become the active window.")
    _notepad_window_title = window.active_window_title
    return _notepad_window_title

if __name__ == "__main__": main()