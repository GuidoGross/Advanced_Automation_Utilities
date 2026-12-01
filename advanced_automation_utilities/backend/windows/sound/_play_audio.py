from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

import ctypes

_winmm = ctypes.WinDLL("winmm", use_last_error = True)

def _play_audio(audio_path):
    alias = "audio"
    _winmm.mciSendStringW(f"close {alias}", None, 0, None)
    error = _winmm.mciSendStringW(f"open \"{audio_path}\" alias {alias}", None, 0, None)
    if error:
        raise RuntimeError("Could not play the audio file.")
    command = f"play {alias} wait"
    _winmm.mciSendStringW(command, None, 0, None)
    _winmm.mciSendStringW(f"close {alias}", None, 0, None)