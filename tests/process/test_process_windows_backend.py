from types import SimpleNamespace
import advanced_automation_utilities.backend.windows.process._process as process_backend
import advanced_automation_utilities.backend.windows.file._file as file_backend
import pytest

class _Process:
    def __init__(self, name = None, error = None, pid = 1):
        self.name = name
        self.error = error
        self.pid = pid
        self.calls = []

    @property
    def info(self):
        if self.error is not None: raise self.error
        return {"name": self.name, "pid": self.pid}

    def kill(self): self.calls.append("kill")

    def terminate(self): self.calls.append("terminate")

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

def test_process_backend_kills_matching_processes_with_force_and_graceful_modes(monkeypatch):
    class ZombieProcess(Exception): pass

    processes = []
    fake_psutil = SimpleNamespace(
        NoSuchProcess = type("NoSuchProcess", (Exception,), {}),
        AccessDenied = type("AccessDenied", (Exception,), {}),
        ZombieProcess = ZombieProcess,
        process_iter = lambda attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    matching = _Process("NOTEPAD.EXE")
    matching.calls.clear()
    processes[:] = [_Process(error = ZombieProcess()), matching, _Process("else-after-match.exe")]
    process_backend._kill_process("notepad.exe", force = True)
    process_backend._kill_process("notepad.exe", force = False)
    assert matching.calls == ["kill", "terminate"]

def test_process_backend_reports_running_and_not_running_processes(monkeypatch):
    class NoSuchProcess(Exception): pass

    class AccessDenied(Exception): pass

    processes = []
    fake_psutil = SimpleNamespace(
        NoSuchProcess = NoSuchProcess,
        AccessDenied = AccessDenied,
        ZombieProcess = type("ZombieProcess", (Exception,), {}),
        process_iter = lambda attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    processes[:] = [_Process(None), _Process("else.exe"), _Process(error = NoSuchProcess()), _Process("NOTEPAD.EXE")]
    assert process_backend._is_process_running("notepad.exe") is True
    processes[:] = [_Process(None), _Process("else.exe"), _Process(error = AccessDenied())]
    assert process_backend._is_process_running("notepad.exe") is False

def test_process_backend_returns_one_or_multiple_matching_process_ids(monkeypatch):
    processes = []
    fake_psutil = SimpleNamespace(
        NoSuchProcess = type("NoSuchProcess", (Exception,), {}),
        AccessDenied = type("AccessDenied", (Exception,), {}),
        ZombieProcess = type("ZombieProcess", (Exception,), {}),
        process_iter = lambda _attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    processes[:] = [_Process("NOTEPAD.EXE", pid = 4_321)]
    assert process_backend._get_process_id("notepad.exe") == 4_321
    processes[:] = [
        _Process("notepad.exe", pid = 4_321),
        _Process("NOTEPAD.EXE", pid = 8_765),
        _Process("other.exe", pid = 9_876)
    ]
    assert process_backend._get_process_id("notepad.exe") == [4_321, 8_765]

def test_process_backend_returns_none_when_process_is_not_running(monkeypatch):
    processes = [_Process(None), _Process("other.exe")]
    fake_psutil = SimpleNamespace(
        NoSuchProcess = type("NoSuchProcess", (Exception,), {}),
        AccessDenied = type("AccessDenied", (Exception,), {}),
        ZombieProcess = type("ZombieProcess", (Exception,), {}),
        process_iter = lambda _attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    assert process_backend._get_process_id("notepad.exe") is None

def test_process_backend_skips_unavailable_processes_when_getting_ids(monkeypatch):
    class NoSuchProcess(Exception): pass

    class AccessDenied(Exception): pass

    class ZombieProcess(Exception): pass

    processes = [
        _Process(error = NoSuchProcess()),
        _Process(error = AccessDenied()),
        _Process(error = ZombieProcess()),
        _Process("notepad.exe", pid = 4_321)
    ]
    fake_psutil = SimpleNamespace(
        NoSuchProcess = NoSuchProcess,
        AccessDenied = AccessDenied,
        ZombieProcess = ZombieProcess,
        process_iter = lambda _attributes: processes
    )
    monkeypatch.setattr(process_backend, "psutil", fake_psutil)
    assert process_backend._get_process_id("notepad.exe") == 4_321