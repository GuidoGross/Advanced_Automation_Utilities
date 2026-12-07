import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import Clipboard
from tui_utilities import (
    set_window_title, maximize_window, menu, confirm_exit, header, print, wait_for_key
)

def main():
    set_window_title("Clipboard Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Clipboard Test",
            options = {
                "1": "Read, replace, and restore clipboard content",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_clipboard_content_and_snapshot()
            case "E": confirm_exit()

def test_clipboard_content_and_snapshot():
    header("Current clipboard content")
    clipboard = Clipboard()
    snapshot = clipboard.snapshot
    current_content = clipboard.content()
    print([("Current content:", {"bold": True}), (f" {current_content}", {"color": "#00bfff"})])
    print("")
    print([("Current content type:", {"bold": True}), (f" {type(current_content).__name__}", {})])
    print("")
    print("Available current content formats:", bold = True)
    print([
        (f"    - {format}{"\n" if i < len(clipboard.formats) - 1 else ""}", {})
        for i, format in enumerate(clipboard.formats)
    ])
    wait_for_key()
    try:
        header("Updated clipboard content")
        clipboard.set(content = "Hello, world!")
        print([
            ("Updated content:", {"bold": True}),
            (f" {clipboard.content(format = "plain_text")}", {"color": "#00bfff"})
        ])
        print("")
        print([("Updated content type:", {"bold": True}), (f" {type(clipboard.content()).__name__}", {})])
        print("")
        print("Available updated content formats:", bold = True)
        print([
            (f"    - {format}{"\n" if i < len(clipboard.formats) - 1 else ""}", {})
            for i, format in enumerate(clipboard.formats)
        ])
        wait_for_key()
    finally: clipboard.set(content = snapshot)

if __name__ == "__main__": main()