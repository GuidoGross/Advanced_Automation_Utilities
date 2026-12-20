from advanced_automation_utilities.file import File
import advanced_automation_utilities.file.file as _file_module
import advanced_automation_utilities.file._open as _open_action_module
import advanced_automation_utilities.file._create as _create_action_module
import advanced_automation_utilities.file._copy as _copy_action_module
import advanced_automation_utilities.file._move as _move_action_module
import advanced_automation_utilities.file._delete as _delete_action_module
import advanced_automation_utilities.file._file_action as _file_action_module
from types import SimpleNamespace

def test_file_delegates_operations(monkeypatch):
    calls = []

    def create_action(action_name):
        return lambda **arguments: SimpleNamespace(
            execute = lambda: calls.append((action_name, arguments))
        )

    for attribute, action_name in (
        ("_Open", "open"),
        ("_Create", "create"),
        ("_Copy", "copy"),
        ("_Move", "move"),
        ("_Delete", "delete")
    ): monkeypatch.setattr(_file_module, attribute, create_action(action_name))
    File().open("document.txt").create("folder", folder = True)
    File().copy(path = "source", destination = "destination")
    File().move(path = "source", destination = "destination", overwrite = True).delete("folder")
    assert calls == [
        ("open", {"path": "document.txt"}),
        ("create", {"path": "folder", "folder": True, "create_parents": True}),
        ("copy", {"path": "source", "destination": "destination", "overwrite": False}),
        ("move", {"path": "source", "destination": "destination", "overwrite": True}),
        ("delete", {"path": "folder"})
    ]

def test_file_actions_execute_backend_operations(monkeypatch):
    calls = []
    for module, attribute, action in (
        (_open_action_module, "_open_file", "open"),
        (_create_action_module, "_create_file", "create"),
        (_copy_action_module, "_copy_file", "copy"),
        (_move_action_module, "_move_file", "move"),
        (_delete_action_module, "_delete_file", "delete")
    ):
        monkeypatch.setattr(
            module, attribute, lambda *arguments, action = action: calls.append((action, arguments))
        )
    _open_action_module._Open("file.txt").execute()
    _create_action_module._Create("folder", True, False).execute()
    _copy_action_module._Copy("source", "destination", True).execute()
    _move_action_module._Move("source", "destination", False).execute()
    _delete_action_module._Delete("file.txt").execute()
    assert calls == [
        ("open", ("file.txt",)),
        ("create", ("folder", True, False)),
        ("copy", ("source", "destination", True)),
        ("move", ("source", "destination", False)),
        ("delete", ("file.txt",))
    ]

def test_abstract_file_action_probe():
    class FileActionProbe(_file_action_module._FileAction):
        def execute(self): return super().execute()

    assert FileActionProbe().execute() is None