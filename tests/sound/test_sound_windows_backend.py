import advanced_automation_utilities.backend.windows.sound._sound as sound_backend
import advanced_automation_utilities.backend.windows.sound._play_beep_sound as play_beep_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_system_sound as play_system_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_audio as play_audio_backend
import advanced_automation_utilities.backend.windows.sound._speak as speak_backend
from types import SimpleNamespace
from hypothesis import strategies, given
import pytest
import base64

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
    process_calls = []
    fake_subprocess = SimpleNamespace(
        CREATE_NO_WINDOW = 73,
        run = lambda arguments, **kwargs: process_calls.append((arguments, kwargs))
    )
    monkeypatch.setattr(play_beep_sound_backend, "winsound", winsound)
    monkeypatch.setattr(play_system_sound_backend, "winsound", winsound)
    monkeypatch.setattr(play_audio_backend, "_winmm", winmm)
    monkeypatch.setattr(speak_backend, "subprocess", fake_subprocess)
    sound_backend._play_beep_sound(440, 0.125)
    sound_backend._play_system_sound("WARNING")
    sound_backend._play_system_sound("not-a-system-sound")
    sound_backend._play_audio("C:/music/test.wav")
    sound_backend._speak("Ada's test")
    assert beeps == [(440, 125)]
    assert system_sounds == [winsound.MB_ICONEXCLAMATION, winsound.MB_OK]
    assert winmm.commands == [
        "close audio",
        "open \"C:/music/test.wav\" alias audio",
        "play audio wait",
        "close audio"
    ]
    encoded = process_calls[0][0][-1]
    decoded = base64.b64decode(encoded).decode("utf-16-le")
    assert "Speak('Ada''s test')" in decoded
    assert process_calls[0][1] == {"creationflags": 73}
    failing_winmm = _FakeWinMM(open_error = True)
    monkeypatch.setattr(play_audio_backend, "_winmm", failing_winmm)
    with pytest.raises(RuntimeError, match = "Could not play"):
        sound_backend._play_audio("C:/music/unreadable.wav")
    assert failing_winmm.commands == ["close audio", "open \"C:/music/unreadable.wav\" alias audio"]

@given(spoken_text = strategies.text(min_size = 1, max_size = 200))
def test_speak_backend_escapes_text_in_the_powershell_string_literal(spoken_text, monkeypatch):
    captured = {}

    def fake_run(arguments, **kwargs):
        captured["encoded_command"] = arguments[arguments.index("-EncodedCommand") + 1]

    monkeypatch.setattr(speak_backend.subprocess, "run", fake_run)
    speak_backend._speak(spoken_text)
    decoded_command = base64.b64decode(captured["encoded_command"]).decode("utf-16-le")
    start = decoded_command.index("Speak('") + len("Speak('")
    end = decoded_command.rindex("')")
    embedded_literal = decoded_command[start:end]
    assert embedded_literal.replace("''", "'") == spoken_text