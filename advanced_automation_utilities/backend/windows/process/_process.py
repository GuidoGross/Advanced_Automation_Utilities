from .._windows_backend_utilities import _ensure_windows, _EXECUTABLE_EXTENSIONS

_ensure_windows()

from .._windows_processes import _find_processes
import os
lazy import shutil
lazy import subprocess
lazy import psutil

_PRIORITY_CLASSES = {
    "idle": 0x40,
    "below_normal": 0x4000,
    "normal": 0x20,
    "above_normal": 0x8000,
    "high": 0x80,
    "realtime": 0x100
}
_PRIORITIES = {priority_class: priority for priority, priority_class in _PRIORITY_CLASSES.items()}

def _start_process(executable_path):
    resolved_path = shutil.which(executable_path) or os.path.abspath(executable_path)
    extension = os.path.splitext(resolved_path)[1].lower()
    if extension not in _EXECUTABLE_EXTENSIONS:
        raise ValueError("The process path must have an .exe, .com, .bat, or .cmd extension.")
    if not os.path.isfile(resolved_path):
        raise FileNotFoundError(f"The executable \"{executable_path}\" could not be found.")
    working_directory = os.path.dirname(resolved_path)
    if extension in {".exe", ".com"}: subprocess.Popen([resolved_path], cwd = working_directory)
    else: subprocess.Popen(["cmd.exe", "/d", "/c", resolved_path], cwd = working_directory)

def _kill_process(process_name):
    denied_process_ids = []
    for process in _find_processes(process_name):
        try: process.kill()
        except psutil.NoSuchProcess: continue
        except psutil.AccessDenied: denied_process_ids.append(process.info["pid"])
    if denied_process_ids:
        raise PermissionError(
            f"Could not terminate \"{process_name}\". Access denied to process IDs: {denied_process_ids}."
        )

def _set_process_priority(process_name, priority):
    processes = _find_processes(process_name)
    if not processes:
        raise ProcessLookupError(f"No running process named \"{process_name}\" was found.")
    priority_class = _PRIORITY_CLASSES[priority]
    denied_process_ids = []
    for process in processes:
        try:
            previous_priority_class = process.nice()
            process.nice(priority_class)
            if process.nice() != priority_class:
                process.nice(previous_priority_class)
                denied_process_ids.append(process.info["pid"])
        except psutil.NoSuchProcess: continue
        except psutil.AccessDenied: denied_process_ids.append(process.info["pid"])
    if not denied_process_ids: return
    message = f"Could not change the priority of \"{process_name}\". Access denied to process IDs: {denied_process_ids}."
    if priority == "realtime": message += " The realtime priority requires administrator privileges."
    raise PermissionError(message)

def _is_process_running(process_name):
    return bool(_find_processes(process_name))

def _get_process_id(process_name):
    process_ids = [process.info["pid"] for process in _find_processes(process_name)]
    if not process_ids: return None
    return process_ids[0] if len(process_ids) == 1 else process_ids

def _get_process_priority(process_name):
    priorities = []
    denied_process_ids = []
    for process in _find_processes(process_name):
        try: priorities.append(_PRIORITIES[process.nice()])
        except psutil.NoSuchProcess: continue
        except psutil.AccessDenied: denied_process_ids.append(process.info["pid"])
    if denied_process_ids:
        raise PermissionError(
            f"Could not read the priority of \"{process_name}\". Access denied to process IDs: {denied_process_ids}."
        )
    if not priorities: return None
    return priorities[0] if len(priorities) == 1 else priorities