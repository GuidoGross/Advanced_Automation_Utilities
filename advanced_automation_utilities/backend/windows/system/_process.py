from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import psutil

def _is_process_running(process):
    lower_case_process = process.lower()
    for process in psutil.process_iter(["name"]):
        try:
            if process.info["name"] and process.info["name"].lower() == lower_case_process: return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass
    return False

def _kill_process(process_name, force):
    lower_case_process = process_name.lower()
    for process in psutil.process_iter(["name"]):
        try:
            if process.info["name"] and process.info["name"].lower() == lower_case_process:
                process.kill() if force else process.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess): pass