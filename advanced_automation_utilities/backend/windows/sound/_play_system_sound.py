from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import winsound

def _play_system_sound(sound_name):
    sounds = {
        "info": winsound.MB_ICONASTERISK,
        "warning": winsound.MB_ICONEXCLAMATION,
        "error": winsound.MB_ICONHAND,
        "question": winsound.MB_ICONQUESTION,
        "ok": winsound.MB_OK
    }
    sound_flag = sounds.get(sound_name.lower(), winsound.MB_OK)
    winsound.MessageBeep(sound_flag)