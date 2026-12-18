import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from examples.examples_utilities import start_stop_script
from advanced_automation_utilities import Mouse, Keyboard, Timing, Sound, Scheduler, lock
from advanced_automation_utilities.presets import MOUSE_NORMAL, KEYBOARD_NORMAL
from tui_utilities import (
    set_window_title, maximize_window, menu, confirm_exit, header, print, success_message
)

def main():
    set_window_title("Scheduler Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Scheduler Test",
            options = {
                "1": "Schedule a one-off task",
                "2": "Schedule a repeating task",
                "3": "Run concurrent tasks",
                "4": "Pause and resume a task",
                "5": "Cancel a task",
                "6": "Lock a controller sequence",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_once_task()
            case "2": test_repeating_task()
            case "3": test_concurrent_tasks()
            case "4": test_pause_and_resume_task()
            case "5": test_cancel_task()
            case "6": test_controller_lock()
            case "E": confirm_exit()

def test_once_task():
    def once_task():
        mouse = Mouse(MOUSE_NORMAL)
        scheduler = Scheduler()
        header("One-off task")
        print([
            ("Scheduling a ", {}),
            ("10", {"color": "#00bfff"}),
            (" second mouse wander after a ", {}),
            ("2,5", {"color": "#00bfff"}),
            (" second delay, and waiting for it to finish...", {})
        ], alignment = "center")
        wander = scheduler.once(lambda: mouse.wander(duration = 10), delay = 2.5)
        wander.wait()
        success_message("One-off task completed.")

    start_stop_script(once_task, "One-off task")

def test_repeating_task():
    def repeating_task():
        sound = Sound()
        timing = Timing()
        scheduler = Scheduler()
        header("Repeating task")
        print([
            ("Playing a beep every ", {}),
            ("2,5", {"color": "#00bfff"}),
            (" seconds for ", {}),
            ("5", {"color": "#00bfff"}),
            (" seconds...", {})
        ], alignment = "center")
        play_beep_sound = scheduler.every(
            2.5,
            lambda: sound.play_beep_sound(1_000, 0.25),
            interval_mode = "from_start"
        )
        timing.wait(5)
        play_beep_sound.cancel()
        success_message("Repeating task stopped.")

    start_stop_script(repeating_task, "Repeating task")

def test_concurrent_tasks():
    def concurrent_tasks():
        mouse = Mouse(MOUSE_NORMAL)
        keyboard = Keyboard(KEYBOARD_NORMAL)
        sound = Sound()
        scheduler = Scheduler()
        header("Concurrent tasks")
        print("Mouse, Keyboard and Sound tasks are running concurrently...", alignment = "center")
        write = scheduler.once(lambda: keyboard.write("Running scheduled tasks..."))
        wander_until_write_is_done = scheduler.once(
            lambda: mouse.wander_until(condition_function = lambda: write.is_done)
        )
        notify_tasks_are_running = scheduler.once(lambda: sound.speak("Running scheduled tasks..."))
        wander_until_write_is_done.wait()
        write.wait()
        notify_tasks_are_running.wait()
        success_message("All concurrent tasks completed.")

    start_stop_script(concurrent_tasks, "Concurrent tasks")

def test_pause_and_resume_task():
    def pause_and_resume():
        mouse = Mouse(MOUSE_NORMAL)
        timing = Timing()
        scheduler = Scheduler()
        header("Pause and resume task")
        print([
            ("Wandering for ", {}),
            ("10", {"color": "#00bfff"}),
            (" active seconds with a ", {}),
            ("2,5", {"color": "#00bfff"}),
            (" second pause in the middle...", {})
        ], alignment = "center")
        wander = scheduler.once(lambda: mouse.wander(duration = 10))
        timing.wait(2.5)
        wander.pause()
        print([
            ("\nTask paused for ", {}), ("2,5", {"color": "#00bfff"}), (" seconds...", {})
        ], alignment = "center")
        timing.wait(2.5)
        wander.resume()
        print("\nTask resumed...", alignment = "center")
        wander.wait()
        success_message("Pause and resume completed.")

    start_stop_script(pause_and_resume, "Pause and resume task")

def test_cancel_task():
    def cancel_task():
        mouse = Mouse(MOUSE_NORMAL)
        timing = Timing()
        scheduler = Scheduler()
        header("Cancel task")
        print([
            ("Starting a ", {}), ("10", {"color": "#00bfff"}), (" second mouse wander...", {})
        ], alignment = "center")
        wander = scheduler.once(lambda: mouse.wander(duration = 10))
        print([
            ("\nTask is running. Waiting ", {}),
            ("5", {"color": "#00bfff"}),
            (" seconds before cancelling...", {})
        ], alignment = "center")
        timing.wait(5)
        wander.cancel()
        success_message("Task cancelled.")

    start_stop_script(cancel_task, "Cancel task")

def test_controller_lock():
    def controller_lock():
        mouse = Mouse(MOUSE_NORMAL)
        timing = Timing()
        scheduler = Scheduler()
        header("Controller lock")
        print("Running an exclusive mouse sequence while another task waits...", alignment = "center")

        def locked_mouse_sequence():
            with lock(mouse):
                mouse.move(250, 500)
                timing.wait(1)
                mouse.move(500, 1_000)

        scheduler.once(locked_mouse_sequence)
        timing.wait(0.25)
        scheduler.once(lambda: mouse.move(500, 250))
        scheduler.wait()
        success_message("Locked sequence completed.")

    start_stop_script(controller_lock, "Controller lock")

if __name__ == "__main__": main()