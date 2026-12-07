import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import Power
from tui_utilities import set_window_title, maximize_window, menu, confirm_exit, success_message

def main():
    set_window_title("Power Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Power Test",
            options = {
                "1": "Lock the screen",
                "2": "Sign out",
                "3": "Sleep the computer",
                "4": "Hibernate the computer",
                "5": "Shut down the computer",
                "6": "Restart the computer",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_lock_screen()
            case "2": test_sign_out()
            case "3": test_sleep()
            case "4": test_hibernate()
            case "5": test_shutdown()
            case "6": test_restart()
            case "E": confirm_exit()

def test_lock_screen():
    power = Power()
    power.lock_screen()

def test_sign_out():
    power = Power()
    power.sign_out()

def test_sleep():
    power = Power()
    power.sleep()

def test_hibernate():
    power = Power()
    power.hibernate()

def test_shutdown():
    power = Power()
    success_message("The computer will shut down in 30 seconds")
    power.shutdown(delay = 30)

def test_restart():
    power = Power()
    success_message("The computer will restart in 30 seconds")
    power.restart(delay = 30)

if __name__ == "__main__": main()