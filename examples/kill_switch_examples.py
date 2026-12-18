import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import KillSwitch, Timing
from advanced_automation_utilities.exceptions import KillSwitchTriggered
from tui_utilities import (
    set_window_title, maximize_window, menu, confirm_exit, header, print, success_message, error_message
)

def main():
    set_window_title("Kill Switch Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Kill Switch Test",
            options = {
                "1": "Activate the kill switch and wait for its shortcut",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_kill_switch()
            case "E": confirm_exit()

def test_kill_switch():
    timing = Timing()
    kill_switch = KillSwitch()
    header("Test Kill Switch")
    kill_switch.activate()
    print([
        ("Kill Switch is enabled. Press ", {}),
        ("Ctrl + Shift + Alt + K", {"color": "#00bfff"}),
        (" to abort, or wait 10 seconds for the test to end normally.", {})
    ], alignment = "center")
    try:
        timing.wait(10)
        success_message("Test completed without using Kill Switch.")
    except KillSwitchTriggered: error_message("Test aborted by Kill Switch.")
    finally: kill_switch.deactivate()

if __name__ == "__main__": main()