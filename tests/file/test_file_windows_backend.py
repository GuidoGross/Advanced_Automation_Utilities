import advanced_automation_utilities.backend.windows.file._file as file_backend
import pytest

def test_file_backend_opens_non_executable_file_with_its_default_application(tmp_path, monkeypatch):
    file_path = tmp_path / "document.txt"
    file_path.touch()
    startfile_calls = []
    monkeypatch.setattr(file_backend.os, "startfile", lambda path: startfile_calls.append(path))
    file_backend._open_file(str(file_path))
    assert startfile_calls == [str(file_path)]

def test_file_backend_file_open_rejects_missing_paths_and_executables(tmp_path):
    executable_path = tmp_path / "program.exe"
    executable_path.touch()
    with pytest.raises(FileNotFoundError): file_backend._open_file(str(tmp_path / "missing.txt"))
    with pytest.raises(ValueError, match = r"Process\(\)\.start"):
        file_backend._open_file(str(executable_path))

@pytest.mark.parametrize("extension", [".exe", ".com", ".bat", ".cmd"])
def test_file_backend_does_not_open_executables_as_documents(extension, tmp_path, monkeypatch):
    executable_path = tmp_path / f"program{extension}"
    executable_path.touch()
    monkeypatch.setattr(file_backend.os, "startfile", lambda _path: None)
    with pytest.raises(ValueError, match = r"Process\(\)\.start"):
        file_backend._open_file(str(executable_path))

def test_file_backend_file_operations_create_and_recursively_delete_paths(tmp_path):
    nested_file = tmp_path / "generated" / "nested" / "document.txt"
    file_backend._create_file(str(nested_file), folder = False, create_parents = True)
    assert nested_file.is_file()
    with pytest.raises(FileExistsError):
        file_backend._create_file(str(nested_file), folder = False, create_parents = True)
    nested_folder = tmp_path / "created" / "parent" / "folder"
    file_backend._create_file(str(nested_folder), folder = True, create_parents = True)
    assert nested_folder.is_dir()
    with pytest.raises(FileExistsError):
        file_backend._create_file(str(nested_folder), folder = True, create_parents = True)
    file_backend._delete_file(str(nested_folder.parent.parent))
    file_backend._delete_file(str(nested_file))
    assert not nested_folder.parent.parent.exists()
    assert not nested_file.exists()

def test_file_backend_folder_creation_can_require_existing_parents(tmp_path):
    folder_path = tmp_path / "missing-parent" / "folder"
    file_path = tmp_path / "missing-file-parent" / "file.txt"
    with pytest.raises(FileNotFoundError):
        file_backend._create_file(str(folder_path), folder = True, create_parents = False)
    with pytest.raises(FileNotFoundError):
        file_backend._create_file(str(file_path), folder = False, create_parents = False)

def test_file_backend_deletes_symbolic_links_without_following_them(monkeypatch, tmp_path):
    link_path = tmp_path / "link"
    unlink_calls = []
    monkeypatch.setattr(type(link_path), "is_symlink", lambda _path: True)
    monkeypatch.setattr(type(link_path), "unlink", lambda path: unlink_calls.append(path))
    file_backend._delete_file(link_path)
    assert unlink_calls == [link_path]

def test_file_backend_file_copy_move_and_destination_collisions(tmp_path):
    source_path = tmp_path / "source.txt"
    source_path.write_text("contents", encoding = "utf-8")
    destination_folder = tmp_path / "destination"
    destination_folder.mkdir()
    file_backend._copy_file(str(source_path), str(destination_folder))
    copied_path = destination_folder / source_path.name
    assert copied_path.read_text(encoding = "utf-8") == "contents"
    with pytest.raises(FileExistsError):
        file_backend._copy_file(str(source_path), str(destination_folder))
    with pytest.raises(FileExistsError): file_backend._copy_file(str(source_path), str(copied_path))
    copied_path.write_text("old contents", encoding = "utf-8")
    file_backend._copy_file(str(source_path), str(copied_path), overwrite = True)
    assert copied_path.read_text(encoding = "utf-8") == "contents"
    moved_path = tmp_path / "moved.txt"
    file_backend._move_file(str(source_path), str(moved_path))
    assert moved_path.read_text(encoding = "utf-8") == "contents"
    assert not source_path.exists()
    with pytest.raises(FileExistsError): file_backend._move_file(str(moved_path), str(copied_path))
    copied_path.write_text("old contents", encoding = "utf-8")
    file_backend._move_file(str(moved_path), str(copied_path), overwrite = True)
    assert copied_path.read_text(encoding = "utf-8") == "contents"
    assert not moved_path.exists()

def test_file_backend_folder_copy_move_and_self_copy_protection(tmp_path):
    source_folder = tmp_path / "source"
    source_folder.mkdir()
    (source_folder / "document.txt").write_text("contents", encoding = "utf-8")
    destination_folder = tmp_path / "destination"
    destination_folder.mkdir()
    file_backend._copy_file(str(source_folder), str(destination_folder))
    copied_folder = destination_folder / source_folder.name
    assert (copied_folder / "document.txt").read_text(encoding = "utf-8") == "contents"
    with pytest.raises(FileExistsError):
        file_backend._copy_file(str(source_folder), str(destination_folder))
    with pytest.raises(FileExistsError):
        file_backend._copy_file(str(source_folder), str(destination_folder), overwrite = True)
    with pytest.raises(FileExistsError):
        file_backend._move_file(str(source_folder), str(destination_folder), overwrite = True)
    with pytest.raises(ValueError, match = "itself"):
        file_backend._copy_file(str(source_folder), str(source_folder / "nested"))
    with pytest.raises(ValueError, match = "itself"):
        file_backend._move_file(str(source_folder), str(source_folder / "nested"))
    moved_folder = tmp_path / "moved"
    file_backend._move_file(str(source_folder), str(moved_folder))
    assert (moved_folder / "document.txt").read_text(encoding = "utf-8") == "contents"
    assert not source_folder.exists()

def test_file_backend_file_operations_report_missing_sources(tmp_path):
    missing_path = tmp_path / "missing.txt"
    with pytest.raises(FileNotFoundError): file_backend._delete_file(str(missing_path))
    with pytest.raises(FileNotFoundError):
        file_backend._copy_file(str(missing_path), str(tmp_path / "copy.txt"))
    with pytest.raises(FileNotFoundError):
        file_backend._move_file(str(missing_path), str(tmp_path / "move.txt"))