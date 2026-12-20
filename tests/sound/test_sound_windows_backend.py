import advanced_automation_utilities.backend.windows.sound._play_beep_sound as play_beep_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_system_sound as play_system_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_audio as play_audio_backend
import advanced_automation_utilities.backend.windows.sound._speak as speak_backend
from types import SimpleNamespace
from hypothesis import strategies, given, example
import pytest
import base64
import re

class _FakeWinMM:
    def __init__(self, open_error = False):
        self.commands = []
        self.open_error = open_error

    def mciSendStringW(self, command, *_):
        self.commands.append(command)
        return int(self.open_error and command.startswith("open "))

def test_sound_backend_uses_safe_win32_commands_and_reports_open_errors(monkeypatch):
    beeps = []
    system_sounds = []
    winsound = SimpleNamespace(
        MB_ICONASTERISK = 1,
        MB_ICONEXCLAMATION = 2,
        MB_ICONHAND = 3,
        MB_ICONQUESTION = 4,
        MB_OK = 5,
        Beep = lambda frequency, duration: beeps.append((frequency, duration)),
        MessageBeep = lambda flag: system_sounds.append(flag)
    )
    winmm = _FakeWinMM()
    monkeypatch.setattr(play_beep_sound_backend, "winsound", winsound)
    monkeypatch.setattr(play_system_sound_backend, "winsound", winsound)
    monkeypatch.setattr(play_audio_backend, "_winmm", winmm)
    play_beep_sound_backend._play_beep_sound(440, 0.125)
    play_system_sound_backend._play_system_sound("warning")
    play_audio_backend._play_audio("C:/music/test.wav")
    assert beeps == [(440, 125)]
    assert system_sounds == [winsound.MB_ICONEXCLAMATION]
    assert winmm.commands == [
        "close audio", "open \"C:/music/test.wav\" alias audio", "play audio wait", "close audio"
    ]
    failing_winmm = _FakeWinMM(open_error = True)
    monkeypatch.setattr(play_audio_backend, "_winmm", failing_winmm)
    with pytest.raises(RuntimeError, match = "Could not play"):
        play_audio_backend._play_audio("C:/music/unreadable.wav")
    assert failing_winmm.commands == ["close audio", "open \"C:/music/unreadable.wav\" alias audio"]

@given(spoken_text = strategies.text(min_size = 1, max_size = 200))
@example(spoken_text = "don’t stop")
@example(spoken_text = "hi’); Get-Date; (’")
def test_speak_backend_never_places_the_text_in_the_powershell_command(spoken_text, monkeypatch):
    commands = []

    def fake_run(arguments, **_kwargs):
        commands.append(base64.b64decode(arguments[-1]).decode("utf-16-le"))
        return SimpleNamespace(returncode = 0)

    monkeypatch.setattr(speak_backend.subprocess, "run", fake_run)
    speak_backend._speak(spoken_text)
    encoded_text = re.search(r"FromBase64String\('([A-Za-z0-9+/=]*)'\)", commands[0])
    assert encoded_text is not None
    assert base64.b64decode(encoded_text.group(1)).decode("utf-16-le") == spoken_text
    assert commands[0].count("'") == 4

def test_speak_backend_reports_synthesis_errors(monkeypatch):
    monkeypatch.setattr(
        speak_backend.subprocess, "run", lambda *_arguments, **_kwargs: SimpleNamespace(returncode = 1)
    )
    with pytest.raises(RuntimeError, match = "could not synthesize"): speak_backend._speak("Hello")