from advanced_automation_utilities.exceptions import AudioSessionNotFoundError
import advanced_automation_utilities.backend.windows.sound._audio_volume as audio_volume_backend
import advanced_automation_utilities.backend.windows.sound._play_beep_sound as play_beep_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_system_sound as play_system_sound_backend
import advanced_automation_utilities.backend.windows.sound._play_audio as play_audio_backend
import advanced_automation_utilities.backend.windows.sound._speak as speak_backend
from types import SimpleNamespace
from hypothesis import strategies, given, example
import uuid
import pytest
import ctypes
import base64
import re

def _guid_bytes(interface_id): return uuid.UUID(interface_id).bytes_le

def _output(arguments): return arguments[-1]._obj

class _FakeCom:
    def __init__(self, process_ids_by_device, default_device_error = None):
        self.process_ids_by_device = process_ids_by_device
        self.default_device_error = default_device_error
        self.objects = {}
        self.released = []
        self.levels = {}
        self.mutes = {}

    def create(self, kind, data = None):
        handle = len(self.objects) + 1
        self.objects[handle] = (kind, data)
        return handle

    def call_method(self, interface, method, *arguments):
        kind, data = self.objects[interface.value]
        index = method[0]
        match kind, index:
            case _, 2: self.released.append(interface.value)
            case "enumerator", 3:
                _output(arguments).value = self.create("collection", list(self.process_ids_by_device))
            case "enumerator", 4:
                if self.default_device_error is not None: raise self.default_device_error
                _output(arguments).value = self.create("device", "default")
            case "collection", 3: _output(arguments).value = len(data)
            case "collection", 4: _output(arguments).value = self.create("device", data[arguments[0]])
            case "device", 3: _output(arguments).value = self.activate(data, bytes(arguments[0]._obj))
            case "session_manager", 5: _output(arguments).value = self.create("session_enumerator", data)
            case "session_enumerator", 3: _output(arguments).value = len(self.process_ids_by_device[data])
            case "session_enumerator", 4:
                process_id = self.process_ids_by_device[data][arguments[0]]
                _output(arguments).value = self.create("session_control", process_id)
            case "session_control", 0:
                _output(arguments).value = self.query_interface(data, bytes(arguments[0]._obj))
            case "session_control_2", 14: _output(arguments).value = data
            case ("endpoint_volume", 7) | ("simple_volume", 3): self.levels[data] = arguments[0]
            case ("endpoint_volume", 9) | ("simple_volume", 4):
                _output(arguments).value = self.levels[data]
            case ("endpoint_volume", 14) | ("simple_volume", 5): self.mutes[data] = arguments[0]
            case ("endpoint_volume", 15) | ("simple_volume", 6):
                _output(arguments).value = self.mutes[data]
        return 0

    def activate(self, device, interface_id):
        if interface_id == _guid_bytes(audio_volume_backend._ENDPOINT_VOLUME_INTERFACE_ID):
            return self.create("endpoint_volume", "system")
        assert interface_id == _guid_bytes(audio_volume_backend._SESSION_MANAGER_INTERFACE_ID)
        return self.create("session_manager", device)

    def query_interface(self, process_id, interface_id):
        if interface_id == _guid_bytes(audio_volume_backend._SESSION_CONTROL_INTERFACE_ID):
            return self.create("session_control_2", process_id)
        assert interface_id == _guid_bytes(audio_volume_backend._SIMPLE_VOLUME_INTERFACE_ID)
        return self.create("simple_volume", process_id)

class _FakeOle32:
    def __init__(self, fake_com, initialization_result = 0):
        self.fake_com = fake_com
        self.initialization_result = initialization_result
        self.initialization_flags = []
        self.uninitialize_calls = 0

    def CoInitializeEx(self, reserved, flags):
        self.initialization_flags.append(flags)
        return self.initialization_result

    def CoUninitialize(self): self.uninitialize_calls += 1

    def CoCreateInstance(self, class_id, outer, context, interface_id, output):
        assert bytes(class_id._obj) == _guid_bytes(audio_volume_backend._DEVICE_ENUMERATOR_CLASS_ID)
        expected_interface_id = _guid_bytes(audio_volume_backend._DEVICE_ENUMERATOR_INTERFACE_ID)
        assert bytes(interface_id._obj) == expected_interface_id
        output._obj.value = self.fake_com.create("enumerator")

@pytest.fixture
def fake_com(monkeypatch):
    def install(process_ids_by_device = None, default_device_error = None, initialization_result = 0):
        com = _FakeCom(process_ids_by_device or {}, default_device_error)
        ole32 = _FakeOle32(com, initialization_result)
        monkeypatch.setattr(audio_volume_backend, "_call_method", com.call_method)
        monkeypatch.setattr(audio_volume_backend, "_ole32", ole32)
        return com, ole32

    return install

class _FakeWinMM:
    def __init__(self, open_error = False):
        self.commands = []
        self.open_error = open_error

    def mciSendStringW(self, command, *_):
        self.commands.append(command)
        return int(self.open_error and command.startswith("open "))

def test_audio_volume_backend_calls_methods_through_the_virtual_table():
    received_values = []
    prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_int)
    methods = [
        prototype(lambda _interface, value: received_values.append(value) or 0),
        prototype(lambda _interface, _value: -2_147_024_809)
    ]
    virtual_table = (ctypes.c_void_p * 2)(*[ctypes.cast(method, ctypes.c_void_p) for method in methods])
    com_object = ctypes.c_void_p(ctypes.addressof(virtual_table))
    interface = ctypes.c_void_p(ctypes.addressof(com_object))
    audio_volume_backend._call_method(interface, (0, (ctypes.c_int,)), 42)
    assert received_values == [42]
    with pytest.raises(OSError): audio_volume_backend._call_method(interface, (1, (ctypes.c_int,)), 0)

def test_audio_volume_backend_controls_the_master_volume_and_releases_every_interface(fake_com):
    com, ole32 = fake_com()
    audio_volume_backend._set_volume(25, None)
    assert com.levels == {"system": 0.25}
    assert audio_volume_backend._get_volume(None) == 25
    audio_volume_backend._set_mute(True, None)
    assert audio_volume_backend._is_muted(None) is True
    audio_volume_backend._set_mute(False, None)
    assert audio_volume_backend._is_muted(None) is False
    assert sorted(com.released) == sorted(com.objects)
    assert ole32.initialization_flags == [audio_volume_backend._COINIT_MULTITHREADED] * 6
    assert ole32.uninitialize_calls == 6

def test_audio_volume_backend_controls_every_session_of_an_application_on_every_device(
    fake_com, monkeypatch
):
    com, _ = fake_com({"speakers": [0, 501, 777], "headphones": [502]})
    monkeypatch.setattr(
        audio_volume_backend,
        "_find_processes",
        lambda process_name: [SimpleNamespace(info = {"pid": 501}), SimpleNamespace(info = {"pid": 502})]
    )
    audio_volume_backend._set_volume(40, "app.exe")
    assert com.levels == {501: 0.4, 502: 0.4}
    com.levels[502] = 0.7
    assert audio_volume_backend._get_volume("app.exe") == 70
    audio_volume_backend._set_mute(False, "app.exe")
    com.mutes[501] = True
    assert audio_volume_backend._is_muted("app.exe") is False
    audio_volume_backend._set_mute(True, "app.exe")
    assert audio_volume_backend._is_muted("app.exe") is True
    assert set(com.mutes) == {501, 502}
    assert sorted(com.released) == sorted(com.objects)

def test_audio_volume_backend_reports_applications_without_audio_sessions(fake_com, monkeypatch):
    com, ole32 = fake_com({"speakers": [0, 777]})
    monkeypatch.setattr(
        audio_volume_backend,
        "_find_processes",
        lambda process_name: [SimpleNamespace(info = {"pid": 501})]
    )
    with pytest.raises(AudioSessionNotFoundError, match = "\"app.exe\""):
        audio_volume_backend._get_volume("app.exe")
    assert sorted(com.released) == sorted(com.objects)
    assert ole32.uninitialize_calls == 1

def test_audio_volume_backend_reports_a_missing_output_device(fake_com):
    not_found_error = OSError(None, "Element not found.", None, audio_volume_backend._ELEMENT_NOT_FOUND)
    fake_com(default_device_error = not_found_error)
    with pytest.raises(RuntimeError, match = "no active audio output device"):
        audio_volume_backend._get_volume(None)
    fake_com(default_device_error = OSError(None, "Access denied.", None, -2_147_024_891))
    with pytest.raises(OSError, match = "Access denied"): audio_volume_backend._get_volume(None)

@pytest.mark.parametrize(
    "initialization_result, expected_uninitialize_calls",
    [(0, 1), (1, 1), (ctypes.c_long(0x80010106).value, 0)],
    ids = ["initialized", "already_initialized", "other_apartment"]
)
def test_audio_volume_backend_uninitializes_com_only_when_it_initialized_it(
    initialization_result, expected_uninitialize_calls, fake_com
):
    com, ole32 = fake_com(initialization_result = initialization_result)
    com.levels["system"] = 0.5
    assert audio_volume_backend._get_volume(None) == 50
    assert ole32.uninitialize_calls == expected_uninitialize_calls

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