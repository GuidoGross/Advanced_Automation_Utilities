from advanced_automation_utilities.sound import Sound
from advanced_automation_utilities.sound._play_system_sound import _PlaySystemSound
from advanced_automation_utilities.sound._play_audio import _PlayAudio
from advanced_automation_utilities.sound._speak import _Speak
from advanced_automation_utilities.sound._set_volume import _SetVolume
import advanced_automation_utilities.sound.sound as sound_module
import advanced_automation_utilities.sound._sound_action as sound_action_module
import advanced_automation_utilities.sound._set_volume as _set_volume_module
import advanced_automation_utilities.sound._mute as _mute_module
import advanced_automation_utilities.sound._unmute as _unmute_module
import advanced_automation_utilities.sound._play_beep_sound as _play_beep_sound_module
import advanced_automation_utilities.sound._play_system_sound as _play_system_sound_module
import advanced_automation_utilities.sound._play_audio as _play_audio_module
import advanced_automation_utilities.sound._speak as _speak_module
import advanced_automation_utilities.sound._volume as _volume_module
import advanced_automation_utilities.sound._is_muted as _is_muted_module
from types import SimpleNamespace
from hypothesis import strategies, given
import pytest

class FakeSound:
    def __init__(self):
        self.beeps = []
        self.spoken = []
        self.system_sounds = []
        self.audio_played = []

@pytest.fixture
def fake_sound(monkeypatch):
    sound = FakeSound()
    monkeypatch.setattr(
        _play_beep_sound_module,
        "_play_beep_sound",
        lambda frequency, duration: sound.beeps.append((frequency, int(duration * 1_000)))
    )
    monkeypatch.setattr(_speak_module, "_speak", lambda text: sound.spoken.append(text))
    monkeypatch.setattr(
        _play_system_sound_module,
        "_play_system_sound",
        lambda sound_name: sound.system_sounds.append(sound_name)
    )
    monkeypatch.setattr(
        _play_audio_module, "_play_audio", lambda audio_path: sound.audio_played.append(audio_path)
    )
    return sound

def test_sound_facade_delegates_to_actions(monkeypatch):
    recorded_calls = []
    for action_attribute, action_name in (
        ("_PlaySystemSound", "system-sound"), ("_PlayAudio", "audio"), ("_Speak", "speak")
    ):
        monkeypatch.setattr(
            sound_module,
            action_attribute,
            lambda *arguments, action_name = action_name, **keyword_arguments: SimpleNamespace(
                execute = lambda: recorded_calls.append(
                    (action_name, arguments, keyword_arguments)
                ) or action_name
            )
        )
    sound = sound_module.Sound()
    sound.play_system_sound("ok")
    sound.play_audio("alert.wav")
    sound.speak("hello")
    assert [name for name, _, _ in recorded_calls] == ["system-sound", "audio", "speak"]

def test_abstract_sound_action_probe():
    class SoundActionProbe(sound_action_module._SoundAction):
        def execute(self): return super().execute()

    assert SoundActionProbe().execute() is None

def test_volume_actions_send_the_level_mute_state_and_process_to_the_backend(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _set_volume_module, "_set_volume", lambda level, process: calls.append(("volume", level, process))
    )
    monkeypatch.setattr(
        _mute_module, "_set_mute", lambda muted, process: calls.append(("mute", muted, process))
    )
    monkeypatch.setattr(
        _unmute_module, "_set_mute", lambda muted, process: calls.append(("mute", muted, process))
    )
    sound = Sound()
    assert sound.set_volume(30).mute().unmute() is sound
    assert sound.set_volume(80, process = "app.exe").mute("app.exe").unmute("app.exe") is sound
    assert calls == [
        ("volume", 30, None),
        ("mute", True, None),
        ("mute", False, None),
        ("volume", 80, "app.exe"),
        ("mute", True, "app.exe"),
        ("mute", False, "app.exe")
    ]

@given(level = strategies.integers(0, 100))
def test_set_volume_accepts_every_percentage(level, monkeypatch):
    levels = []
    monkeypatch.setattr(_set_volume_module, "_set_volume", lambda level, process: levels.append(level))
    _SetVolume(level).execute()
    assert levels == [level]

@given(
    level = strategies.one_of(strategies.integers(max_value = -1), strategies.integers(min_value = 101))
)
def test_set_volume_rejects_levels_outside_the_percentage_range(level):
    with pytest.raises(ValueError, match = "Volume level must be between 0 and 100"): _SetVolume(level)

@given(
    frequency = strategies.integers(37, 32_767),
    duration = strategies.floats(min_value = 0.001, max_value = 5, allow_nan = False)
)
def test_play_beep_sound_converts_seconds_to_milliseconds(frequency, duration, fake_sound):
    Sound().play_beep_sound(frequency = frequency, duration = duration)
    captured_frequency, captured_duration_ms = fake_sound.beeps[-1]
    assert captured_frequency == frequency
    assert captured_duration_ms == int(duration * 1_000)

@given(
    sound_type = strategies.sampled_from(["info", "warning", "error", "question", "ok", "INFO", "Warning"])
)
def test_play_system_sound_accepts_every_valid_type_any_case(sound_type, monkeypatch):
    monkeypatch.setattr(_play_system_sound_module, "_play_system_sound", lambda sound_type: None)
    _PlaySystemSound(sound_type)

def test_play_system_sound_action_calls_backend(monkeypatch):
    recorded_calls = []
    monkeypatch.setattr(
        _play_system_sound_module,
        "_play_system_sound",
        lambda sound_type: recorded_calls.append(sound_type)
    )
    _PlaySystemSound("ok").execute()
    assert recorded_calls == ["ok"]

def test_play_system_sound_rejects_an_invalid_type():
    with pytest.raises(ValueError): _PlaySystemSound("not_a_real_sound")

def test_play_audio_delegates_to_the_backend(tmp_path, monkeypatch):
    audio_file = tmp_path / "sound.wav"; audio_file.write_bytes(b"\x00")
    played = []
    monkeypatch.setattr(_play_audio_module, "_play_audio", lambda path: played.append(path))
    _PlayAudio(str(audio_file)).execute()
    assert played == [str(audio_file)]

def test_play_audio_rejects_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError): _PlayAudio(str(tmp_path / "does_not_exist.wav"))

@given(text = strategies.text(min_size = 1, max_size = 100))
def test_speak_passes_the_text_through_untouched(text, monkeypatch):
    spoken = []
    monkeypatch.setattr(_speak_module, "_speak", lambda text: spoken.append(text))
    _Speak(text).execute()
    assert spoken == [text]

def test_volume_queries_return_the_backend_values(monkeypatch):
    monkeypatch.setattr(_volume_module, "_get_volume", lambda process: 40 if process is None else 75)
    monkeypatch.setattr(_is_muted_module, "_is_muted", lambda process: process == "app.exe")
    assert Sound().volume() == 40
    assert Sound().volume("app.exe") == 75
    assert Sound().is_muted() is False
    assert Sound().is_muted("app.exe") is True