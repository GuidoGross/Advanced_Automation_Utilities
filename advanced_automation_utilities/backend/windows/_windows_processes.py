from ._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import psutil

def _find_processes(process_name):
    return [
        process for process in psutil.process_iter(["name", "pid"])
        if process.info["name"] and process.info["name"].lower() == process_name.lower()
    ]