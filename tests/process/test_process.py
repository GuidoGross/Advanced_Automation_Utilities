from advanced_automation_utilities import Process
import advanced_automation_utilities.process.process as _process_module
import advanced_automation_utilities.process._is_running as _is_running_module
import advanced_automation_utilities.process._id as _id_module
import advanced_automation_utilities.process._process_action as _process_action_module
import advanced_automation_utilities.process._start as _start_action_module
import advanced_automation_utilities.process._kill as _kill_action_module
from types import SimpleNamespace

def test_process_delegates_actions(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _process_module,
        "_Start",
        lambda **arguments: SimpleNamespace(execute = lambda: calls.append(("start", arguments)))
    )
    monkeypatch.setattr(
        _process_module,
        "_Kill",
        lambda **arguments: SimpleNamespace(execute = lambda: calls.append(("kill", arguments)))
    )
    Process().start("program.exe").kill("program.exe", force = False)
    assert calls == [
        ("start", {"executable_path": "program.exe"}),
        ("kill", {"process": "program.exe", "force": False})
    ]

def test_process_actions_execute_backend_operations(monkeypatch):
    calls = []
    monkeypatch.setattr(
        _start_action_module, "_start_process", lambda path: calls.append(("start", path))
    )
    monkeypatch.setattr(
        _kill_action_module,
        "_kill_process",
        lambda process, force: calls.append(("kill", process, force))
    )
    _start_action_module._Start("program.exe").execute()
    _kill_action_module._Kill("program.exe").execute()
    _kill_action_module._Kill("program.exe", force = False).execute()
    assert calls == [
        ("start", "program.exe"), ("kill", "program.exe", True), ("kill", "program.exe", False)
    ]

def test_process_reports_running_state(monkeypatch):
    monkeypatch.setattr(
        _is_running_module, "_is_process_running", lambda process: process == "running.exe"
    )
    assert Process().is_running("running.exe") is True
    assert Process().is_running("stopped.exe") is False

def test_process_id_returns_process_ids(monkeypatch):
    calls = []
    process_ids = [1234, 5678]

    def get_process_id(process):
        calls.append(process)
        return process_ids

    monkeypatch.setattr(_id_module, "_get_process_id", get_process_id)
    assert Process().id("notepad.exe") == process_ids
    assert calls == ["notepad.exe"]

def test_abstract_process_action_probe():
    class ProcessActionProbe(_process_action_module._ProcessAction):
        def execute(self): return super().execute()

    assert ProcessActionProbe().execute() is None