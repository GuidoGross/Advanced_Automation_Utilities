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

def _kill_process(process_name, force):
    lower_case_process = process_name.lower()
    for process in psutil.process_iter(["name"]):
        try:
            if process.info["name"] and process.info["name"].lower() == lower_case_process:
                process.kill() if force else process.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass

def _is_process_running(process):
    lower_case_process = process.lower()
    for process in psutil.process_iter(["name"]):
        try:
            if process.info["name"] and process.info["name"].lower() == lower_case_process: return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass
    return False

def _get_process_id(process_name):
    lower_case_process = process_name.lower()
    process_ids = []
    for process in psutil.process_iter(["name", "pid"]):
        try:
            process_info = process.info
            if process_info["name"] and process_info["name"].lower() == lower_case_process:
                process_ids.append(process_info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass
    if not process_ids: return None
    if len(process_ids) == 1: return process_ids[0]
    return process_ids