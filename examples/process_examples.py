import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from examples.examples_utilities import start_stop_script
from advanced_automation_utilities import Process, Timing
from tui_utilities import (
    set_window_title,
    maximize_window,
    menu,
    confirm_exit,
    header,
    print,
    wait_for_key,
    success_message,
    error_message
)

PROCESS_NAME = "notepad.exe"

def main():
    set_window_title("Process Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Process Test",
            options = {
                "1": "Start Notepad, lower its priority and inspect matching processes",
                "2": "Close Notepad processes",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_start_and_inspect_process()
            case "2": test_kill_process()
            case "E": confirm_exit()

def test_start_and_inspect_process():
    header("Start and inspect Notepad")
    timing = Timing()
    process = Process()
    process.start(executable_path = PROCESS_NAME)
    timing.wait(1)
    process.set_priority(PROCESS_NAME, "below_normal")
    is_running = process.is_running(process = PROCESS_NAME)
    process_ids = process.id(process = PROCESS_NAME)
    process_priorities = process.priority(process = PROCESS_NAME)
    print([("Is running: ", {"bold": True}), (f"{is_running}", {})])
    print([("Matching process ID(s): ", {"bold": True}), (f"{process_ids}", {})])
    print([("Matching process priority(ies): ", {"bold": True}), (f"{process_priorities}", {})])
    wait_for_key()

def test_kill_process():
    def kill_process():
        header("Close Notepad processes")
        process = Process()
        print("This affects every process named notepad.exe, not only one started by this example.")
        selection = menu(
            title = "Confirm process termination",
            options = {
                "1": "Terminate",
                "2": "Cancel"
            }
        )
        match selection:
            case "1":
                process.kill(PROCESS_NAME)
                success_message("Terminated Notepad processes.")
            case "2": error_message("Process termination cancelled.")

    start_stop_script(kill_process, "Close Notepad processes")

if __name__ == "__main__": main()