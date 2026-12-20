from .._windows_backend_utilities import _ensure_windows, _EXECUTABLE_EXTENSIONS

_ensure_windows()

import os
lazy import shutil
lazy import subprocess
lazy import psutil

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

def _find_processes(process_name):
    return [
        process for process in psutil.process_iter(["name", "pid"])
        if process.info["name"] and process.info["name"].lower() == process_name.lower()
    ]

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

def _is_process_running(process_name):
    return bool(_find_processes(process_name))

def _get_process_id(process_name):
    process_ids = [process.info["pid"] for process in _find_processes(process_name)]
    if not process_ids: return None
    return process_ids[0] if len(process_ids) == 1 else process_ids