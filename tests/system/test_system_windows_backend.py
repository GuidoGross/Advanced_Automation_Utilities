from advanced_automation_utilities.exceptions import WindowNotFoundError
import advanced_automation_utilities.backend.windows.system._system as system_backend
import advanced_automation_utilities.backend.windows.system._clipboard as clipboard_backend
import advanced_automation_utilities.backend.windows.system._process as process_backend
import advanced_automation_utilities.backend.windows.system._file as file_backend
import advanced_automation_utilities.backend.windows.system._window as window_backend
import advanced_automation_utilities.backend.windows.system._power as power_backend
from types import SimpleNamespace
import ctypes
import pytest

class _FakeSystemUser32:
    def __init__(self, kernel32):
        self.kernel32 = kernel32
        self.windows = {
            1: ("near match", True), 2: ("wanted", True), 3: ("wanted", False), 4: ("", True)
        }
        self.active_window = 2
        self.clipboard_handle = 0
        self.clipboard_open = False
        self.open_clipboard_results = [True]
        self.create_window_result = 99
        self.empty_clipboard_result = True
        self.set_clipboard_result = True
        self.enum_windows_result = True
        self.foreground_result = True
        self.window_position_result = True
        self.post_message_result = True
        self.calls = []

    def CreateWindowExW(self, *arguments):
        self.calls.append(("create_window", arguments))
        return self.create_window_result

    def DestroyWindow(self, window_handle):
        self.calls.append(("destroy_window", window_handle))
        return True

    def OpenClipboard(self, owner_window):
        self.calls.append(("open_clipboard", owner_window))
        result = self.open_clipboard_results.pop(0) if self.open_clipboard_results else True
        self.clipboard_open = result
        return result

    def CloseClipboard(self):
        self.calls.append(("close_clipboard",))
        self.clipboard_open = False
        return True

    def EmptyClipboard(self):
        self.calls.append(("empty_clipboard",))
        self.clipboard_handle = 0
        return self.empty_clipboard_result

    def GetClipboardData(self, clipboard_format):
        self.calls.append(("get_clipboard_data", clipboard_format))
        return self.clipboard_handle

    def SetClipboardData(self, clipboard_format, memory_handle):
        self.calls.append(("set_clipboard_data", clipboard_format, memory_handle))
        if not self.set_clipboard_result: return 0
        self.clipboard_handle = memory_handle
        return memory_handle

    def EnumWindows(self, callback, parameter):
        for window_handle in self.windows:
            if not callback(window_handle, parameter): return False
        return self.enum_windows_result

    def GetWindowTextLengthW(self, window_handle):
        return len(self.windows[window_handle][0])

    def GetWindowTextW(self, window_handle, buffer, buffer_size):
        buffer.value = self.windows[window_handle][0]
        return len(buffer.value)

    def IsWindowVisible(self, window_handle): return self.windows[window_handle][1]

    def GetForegroundWindow(self): return self.active_window

    def SetForegroundWindow(self, window_handle):
        self.calls.append(("focus_window", window_handle))
        return self.foreground_result

    def SetWindowPos(self, window_handle, insert_after, x, y, width, height, flags):
        self.calls.append(("set_window_position", window_handle, x, y, width, height, flags))
        return self.window_position_result

    def PostMessageW(self, window_handle, message, word_parameter, long_parameter):
        self.calls.append(("post_message", window_handle, message, word_parameter, long_parameter))
        return self.post_message_result

class _FakeSystemKernel32:
    def __init__(self):
        self.memory = {}
        self.freed_handles = []
        self.next_handle = 100
        self.fail_allocation = False
        self.fail_lock = False

    def GlobalAlloc(self, flags, size):
        if self.fail_allocation: return 0
        self.next_handle += 1
        self.memory[self.next_handle] = ctypes.create_string_buffer(size)
        return self.next_handle

    def GlobalLock(self, handle):
        if self.fail_lock or handle not in self.memory: return 0
        return ctypes.addressof(self.memory[handle])

    def GlobalUnlock(self, handle): return 0

    def GlobalFree(self, handle):
        self.freed_handles.append(handle)
        self.memory.pop(handle, None)
        return 0

    def store_text(self, text):
        self.next_handle += 1
        self.memory[self.next_handle] = ctypes.create_unicode_buffer(text)
        return self.next_handle

def _install_fake_system_apis(monkeypatch):
    kernel32 = _FakeSystemKernel32()
    user32 = _FakeSystemUser32(kernel32)
    monkeypatch.setattr(clipboard_backend, "_kernel32", kernel32)
    monkeypatch.setattr(clipboard_backend, "_user32", user32)
    monkeypatch.setattr(window_backend, "_user32", user32)
    monkeypatch.setattr(power_backend, "_user32", user32)
    return user32, kernel32

def test_system_backend_retries_opening_a_busy_clipboard(monkeypatch):
    user32, kernel32 = _install_fake_system_apis(monkeypatch)
    user32.open_clipboard_results = [False, True]
    user32.clipboard_handle = kernel32.store_text("available")
    monkeypatch.setattr(clipboard_backend.time, "sleep", lambda duration: None)
    assert system_backend._get_clipboard_text() == "available"
    assert [call[0] for call in user32.calls].count("open_clipboard") == 2

def test_system_backend_returns_empty_text_when_clipboard_has_no_unicode_data(monkeypatch):
    user32, _ = _install_fake_system_apis(monkeypatch)
    assert system_backend._get_clipboard_text() == ""
    assert user32.clipboard_open is False

def test_system_backend_clipboard_read_error_closes_clipboard(monkeypatch):
    user32, kernel32 = _install_fake_system_apis(monkeypatch)
    user32.clipboard_handle = kernel32.store_text("unreadable")
    kernel32.fail_lock = True
    with pytest.raises(OSError, match = "read text"): system_backend._get_clipboard_text()
    assert user32.clipboard_open is False

def test_system_backend_reads_and_writes_unicode_clipboard_text(monkeypatch):
    user32, kernel32 = _install_fake_system_apis(monkeypatch)
    user32.clipboard_handle = kernel32.store_text("initial 日本語")
    assert system_backend._get_clipboard_text() == "initial 日本語"
    assert user32.clipboard_open is False
    system_backend._set_clipboard_text("changed 😀")
    assert system_backend._get_clipboard_text() == "changed 😀"
    system_backend._set_clipboard_text("")
    assert system_backend._get_clipboard_text() == ""
    assert user32.clipboard_open is False
    assert len([call for call in user32.calls if call[0] == "create_window"]) == 2
    assert len([call for call in user32.calls if call[0] == "destroy_window"]) == 2

def test_system_backend_round_trips_text_with_the_system_clipboard():
    original_clipboard = system_backend._get_clipboard_text()
    test_text = "Clipboard round-trip test"
    try:
        system_backend._set_clipboard_text(test_text)
        assert system_backend._get_clipboard_text() == test_text
    finally: system_backend._set_clipboard_text(original_clipboard)

@pytest.mark.parametrize(
    "failure, message",
    [
        ("create_window", "owner window"),
        ("open_clipboard", "open"),
        ("empty_clipboard", "empty"),
        ("allocate", "allocate"),
        ("lock", "lock"),
        ("set_data", "set text")
    ]
)
def test_system_backend_clipboard_write_errors_release_owned_resources(monkeypatch, failure, message):
    user32, kernel32 = _install_fake_system_apis(monkeypatch)
    match failure:
        case "create_window": user32.create_window_result = 0
        case "open_clipboard":
            user32.open_clipboard_results = [False]
            monkeypatch.setattr(clipboard_backend, "_CLIPBOARD_OPEN_TIMEOUT", 0)
        case "empty_clipboard": user32.empty_clipboard_result = False
        case "allocate": kernel32.fail_allocation = True
        case "lock": kernel32.fail_lock = True
        case "set_data": user32.set_clipboard_result = False
    with pytest.raises(OSError, match = message):
        system_backend._set_clipboard_text("text")
    assert user32.clipboard_open is False
    assert len([call for call in user32.calls if call[0] == "destroy_window"]) == (
        0 if failure == "create_window" else 1
    )
    if failure in {"lock", "set_data"}: assert len(kernel32.freed_handles) == 1

def test_system_window_operations_call_ensure_dpi_aware(monkeypatch):
    dpi_calls = []
    monkeypatch.setattr(window_backend, "_ensure_dpi_aware", lambda: dpi_calls.append("dpi"))
    monkeypatch.setattr(window_backend, "_find_window", lambda title: 1234)
    monkeypatch.setattr(window_backend._user32, "SetWindowPos", lambda *args: 1)
    system_backend._resize_window("title", 800, 600)
    system_backend._move_window("title", 100, 200)
    assert dpi_calls == ["dpi", "dpi"]

def test_system_backend_finds_and_operates_on_exact_visible_window_titles(monkeypatch):
    user32, _ = _install_fake_system_apis(monkeypatch)
    assert system_backend._get_active_window_title() == "wanted"
    user32.active_window = 0
    assert system_backend._get_active_window_title() == ""
    system_backend._focus_window("wanted")
    system_backend._resize_window("wanted", 11.8, 12.2)
    system_backend._move_window("wanted", -3.8, 4.8)
    system_backend._close_window("wanted")
    assert user32.calls == [
        ("focus_window", 2),
        ("set_window_position", 2, 0, 0, 11, 12, window_backend._SWP_NOMOVE),
        ("set_window_position", 2, -3, 4, 0, 0, window_backend._SWP_NOSIZE),
        ("post_message", 2, window_backend._WM_CLOSE, 0, 0)
    ]

def test_system_backend_reports_missing_or_unavailable_windows(monkeypatch):
    user32, _ = _install_fake_system_apis(monkeypatch)
    with pytest.raises(WindowNotFoundError): system_backend._focus_window("Wanted")
    user32.enum_windows_result = False
    with pytest.raises(OSError, match = "enumerate"): system_backend._resize_window("absent", 1, 2)

@pytest.mark.parametrize(
    "operation, result_attribute, message",
    [
        (lambda: system_backend._focus_window("wanted"), "foreground_result", "focus"),
        (lambda: system_backend._resize_window("wanted", 1, 2), "window_position_result", "resize"),
        (lambda: system_backend._move_window("wanted", 1, 2), "window_position_result", "move"),
        (lambda: system_backend._close_window("wanted"), "post_message_result", "close")
    ]
)
def test_system_backend_reports_failed_window_operations(
    monkeypatch, operation, result_attribute, message
):
    user32, _ = _install_fake_system_apis(monkeypatch)
    setattr(user32, result_attribute, False)
    with pytest.raises(OSError, match = message): operation()

class _Process:
    def __init__(self, name = None, error = None):
        self.name = name
        self.error = error
        self.calls = []

    @property
    def info(self):
        if self.error is not None: raise self.error
        return {"name": self.name}

    def kill(self): self.calls.append("kill")

    def terminate(self): self.calls.append("terminate")

def test_system_backend_handles_processes_clipboard_windows_and_launches(monkeypatch):
    class NoSuchProcess(Exception): pass

    class AccessDenied(Exception): pass

    class ZombieProcess(Exception): pass

    processes = []
    fake_psutil = SimpleNamespace(
        NoSuchProcess = NoSuchProcess,
        AccessDenied = AccessDenied,
        ZombieProcess = ZombieProcess,
        process_iter = lambda attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    matching = _Process("NOTEPAD.EXE")
    processes[:] = [_Process(None), _Process("else.exe"), _Process(error = NoSuchProcess()), matching]
    assert system_backend._is_process_running("notepad.exe") is True
    processes[:] = [_Process(None), _Process("else.exe"), _Process(error = AccessDenied())]
    assert system_backend._is_process_running("notepad.exe") is False
    matching.calls.clear()
    processes[:] = [_Process(error = ZombieProcess()), matching, _Process("else-after-match.exe")]
    system_backend._kill_process("notepad.exe", force = True)
    system_backend._kill_process("notepad.exe", force = False)
    assert matching.calls == ["kill", "terminate"]
    launches = []
    started = []
    current_path = {"which": None, "is_file": True}
    fake_subprocess = SimpleNamespace(
        Popen = lambda arguments, **kwargs: launches.append((arguments, kwargs))
    )
    monkeypatch.setattr(file_backend, "subprocess", fake_subprocess)
    monkeypatch.setattr(file_backend.shutil, "which", lambda _: current_path["which"])
    monkeypatch.setattr(file_backend.os.path, "abspath", lambda path: f"absolute/{path}")
    monkeypatch.setattr(file_backend.os.path, "isfile", lambda _: current_path["is_file"])
    monkeypatch.setattr(file_backend.os.path, "dirname", lambda path: f"parent/{path}")
    monkeypatch.setattr(file_backend.os, "startfile", lambda path: started.append(path))
    current_path.update(which = "found.EXE", is_file = True)
    system_backend._open_file("tool")
    current_path.update(which = None, is_file = True)
    system_backend._open_file("program.com")
    system_backend._open_file("script.bat")
    system_backend._open_file("script.cmd")
    current_path.update(is_file = False)
    system_backend._open_file("document.txt")
    assert launches == [
        (["found.EXE"], {"cwd": "parent/found.EXE"}),
        (["absolute/program.com"], {"cwd": "parent/absolute/program.com"}),
        (["cmd.exe", "/d", "/c", "absolute/script.bat"], {"cwd": "parent/absolute/script.bat"}),
        (["cmd.exe", "/d", "/c", "absolute/script.cmd"], {"cwd": "parent/absolute/script.cmd"})
    ]
    assert started == ["document.txt"]

@pytest.mark.parametrize("extension", [".exe", ".com", ".bat", ".cmd"])
def test_system_backend_starts_executable_with_its_parent_as_working_directory(
    extension, tmp_path, monkeypatch
):
    executable_path = tmp_path / f"program{extension}"
    executable_path.touch()
    popen_calls = []
    startfile_calls = []
    monkeypatch.setattr(
        file_backend.subprocess, "Popen", lambda command, cwd: popen_calls.append((command, cwd))
    )
    monkeypatch.setattr(file_backend.os, "startfile", lambda path: startfile_calls.append(path))
    system_backend._open_file(str(executable_path))
    expected_command = (
        ["cmd.exe", "/d", "/c", str(executable_path)]
        if extension in {".bat", ".cmd"} else [str(executable_path)]
    )
    assert popen_calls == [(expected_command, str(tmp_path))]
    assert startfile_calls == []

def test_system_backend_opens_non_executable_file_with_its_default_application(tmp_path, monkeypatch):
    file_path = tmp_path / "document.txt"
    file_path.touch()
    popen_calls = []
    startfile_calls = []
    monkeypatch.setattr(
        file_backend.subprocess, "Popen", lambda *args, **kwargs: popen_calls.append((args, kwargs))
    )
    monkeypatch.setattr(file_backend.os, "startfile", lambda path: startfile_calls.append(path))
    system_backend._open_file(str(file_path))
    assert popen_calls == []
    assert startfile_calls == [str(file_path)]

def test_system_backend_power_operations_delegate_to_the_expected_windows_api(monkeypatch):
    calls = []
    user32 = SimpleNamespace(LockWorkStation = lambda: calls.append(("lock",)))
    powrprof = SimpleNamespace(
        SetSuspendState = lambda *arguments: calls.append(("sleep", *arguments))
    )
    subprocess_calls = []
    fake_subprocess = SimpleNamespace(
        CREATE_NO_WINDOW = 91,
        run = lambda arguments, **kwargs: subprocess_calls.append((arguments, kwargs))
    )
    monkeypatch.setattr(power_backend, "_user32", user32)
    monkeypatch.setattr(power_backend, "_powrprof", powrprof)
    monkeypatch.setattr(power_backend, "subprocess", fake_subprocess)
    system_backend._lock_screen()
    system_backend._sleep()
    system_backend._sign_out()
    system_backend._hibernate()
    system_backend._shutdown(12)
    system_backend._restart(34)
    assert calls == [("lock",), ("sleep", False, True, False)]
    assert subprocess_calls == [
        (["shutdown", "/l"], {"creationflags": 91}),
        (["shutdown", "/h"], {"creationflags": 91}),
        (["shutdown", "/s", "/t", "12"], {"creationflags": 91}),
        (["shutdown", "/r", "/t", "34"], {"creationflags": 91})
    ]