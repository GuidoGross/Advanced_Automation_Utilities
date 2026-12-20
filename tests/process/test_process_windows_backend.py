import advanced_automation_utilities.backend.windows.process._process as process_backend
import advanced_automation_utilities.backend.windows.file._file as file_backend
from types import SimpleNamespace
import pytest

class _NoSuchProcess(Exception): pass

class _AccessDenied(Exception): pass

class _Process:
    def __init__(self, name, pid = 1, kill_error = None):
        self.info = {"name": name, "pid": pid}
        self.kill_error = kill_error
        self.was_killed = False

    def kill(self):
        if self.kill_error is not None: raise self.kill_error
        self.was_killed = True

@pytest.fixture
def fake_processes(monkeypatch):
    processes = []
    fake_psutil = SimpleNamespace(
        NoSuchProcess = _NoSuchProcess,
        AccessDenied = _AccessDenied,
        process_iter = lambda _attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    return processes

def test_process_backend_starts_executables_with_their_parent_as_working_directory(monkeypatch):
    launches = []
    current_path = {"which": None, "is_file": True}
    fake_subprocess = SimpleNamespace(
        Popen = lambda arguments, **kwargs: launches.append((arguments, kwargs))
    )
    monkeypatch.setattr(process_backend, "subprocess", fake_subprocess)
    monkeypatch.setattr(process_backend.shutil, "which", lambda _: current_path["which"])
    monkeypatch.setattr(process_backend.os.path, "abspath", lambda path: f"absolute/{path}")
    monkeypatch.setattr(process_backend.os.path, "isfile", lambda _: current_path["is_file"])
    monkeypatch.setattr(process_backend.os.path, "dirname", lambda path: f"parent/{path}")
    current_path.update(which = "found.EXE", is_file = True)
    process_backend._start_process("tool")
    current_path.update(which = None, is_file = True)
    process_backend._start_process("program.com")
    process_backend._start_process("script.bat")
    process_backend._start_process("script.cmd")
    assert launches == [
        (["found.EXE"], {"cwd": "parent/found.EXE"}),
        (["absolute/program.com"], {"cwd": "parent/absolute/program.com"}),
        (["cmd.exe", "/d", "/c", "absolute/script.bat"], {"cwd": "parent/absolute/script.bat"}),
        (["cmd.exe", "/d", "/c", "absolute/script.cmd"], {"cwd": "parent/absolute/script.cmd"})
    ]

@pytest.mark.parametrize("extension", [".exe", ".com", ".bat", ".cmd"])
def test_process_backend_starts_executable_with_its_parent_as_working_directory(
    extension, tmp_path, monkeypatch
):
    executable_path = tmp_path / f"program{extension}"
    executable_path.touch()
    popen_calls = []
    startfile_calls = []
    monkeypatch.setattr(
        process_backend.subprocess, "Popen", lambda command, cwd: popen_calls.append((command, cwd))
    )
    monkeypatch.setattr(file_backend.os, "startfile", lambda path: startfile_calls.append(path))
    process_backend._start_process(str(executable_path))
    expected_command = (
        ["cmd.exe", "/d", "/c", str(executable_path)]
        if extension in {".bat", ".cmd"} else [str(executable_path)]
    )
    assert popen_calls == [(expected_command, str(tmp_path))]
    assert startfile_calls == []

def test_process_backend_rejects_invalid_or_missing_process_paths(tmp_path):
    document_path = tmp_path / "document.txt"
    document_path.touch()
    with pytest.raises(ValueError, match = "extension"): process_backend._start_process(str(document_path))
    with pytest.raises(FileNotFoundError, match = "could not be found"):
        process_backend._start_process(str(tmp_path / "missing.exe"))

def test_process_backend_kills_only_matching_processes(fake_processes):
    matching, other = _Process("NOTEPAD.EXE"), _Process("other.exe")
    fake_processes[:] = [_Process(None), matching, other]
    process_backend._kill_process("notepad.exe")
    assert matching.was_killed is True
    assert other.was_killed is False

def test_process_backend_ignores_processes_that_end_before_being_killed(fake_processes):
    fake_processes[:] = [_Process("notepad.exe", kill_error = _NoSuchProcess())]
    process_backend._kill_process("notepad.exe")

def test_process_backend_reports_denied_processes_after_killing_the_rest(fake_processes):
    allowed = _Process("notepad.exe", 2)
    fake_processes[:] = [_Process("notepad.exe", 1, _AccessDenied()), allowed]
    with pytest.raises(PermissionError, match = r"\[1\]"): process_backend._kill_process("notepad.exe")
    assert allowed.was_killed is True

def test_process_backend_reports_running_and_not_running_processes(fake_processes):
    fake_processes[:] = [_Process(None), _Process("other.exe"), _Process("NOTEPAD.EXE")]
    assert process_backend._is_process_running("notepad.exe") is True
    assert process_backend._is_process_running("missing.exe") is False

@pytest.mark.parametrize(
    "process_name, expected_result",
    [("other.exe", 9_876), ("notepad.exe", [4_321, 8_765]), ("missing.exe", None)],
    ids = ["one", "multiple", "none"]
)
def test_process_backend_returns_matching_process_ids(process_name, expected_result, fake_processes):
    fake_processes[:] = [
        _Process(None),
        _Process("notepad.exe", 4_321),
        _Process("NOTEPAD.EXE", 8_765),
        _Process("other.exe", 9_876)
    ]
    assert process_backend._get_process_id(process_name) == expected_result