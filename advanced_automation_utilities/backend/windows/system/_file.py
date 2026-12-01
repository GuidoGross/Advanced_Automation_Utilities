from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import os
lazy import shutil
lazy import subprocess

def _open_file(file_path):
    resolved_path = shutil.which(file_path) or os.path.abspath(file_path)
    extension = os.path.splitext(resolved_path)[1].lower()
    if os.path.isfile(resolved_path) and extension in {".exe", ".com"}:
        subprocess.Popen([resolved_path], cwd = os.path.dirname(resolved_path))
    elif os.path.isfile(resolved_path) and extension in {".bat", ".cmd"}:
        subprocess.Popen(["cmd.exe", "/d", "/c", resolved_path], cwd = os.path.dirname(resolved_path))
    else: os.startfile(file_path)