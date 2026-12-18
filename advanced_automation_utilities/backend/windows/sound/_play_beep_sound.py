from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import winsound

def _play_beep_sound(frequency, duration): winsound.Beep(frequency, int(duration * 1_000))