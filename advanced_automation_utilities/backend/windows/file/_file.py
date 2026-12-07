from .._windows_backend_utilities import _ensure_windows, _EXECUTABLE_EXTENSIONS

_ensure_windows()

from pathlib import Path
import os
lazy import shutil

def _open_file(path):
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"The path \"{path}\" could not be found.")
    if file_path.is_file() and file_path.suffix.lower() in _EXECUTABLE_EXTENSIONS:
        raise ValueError("Executable files and command scripts must be started with Process().start().")
    os.startfile(str(file_path))

def _create_file(path, folder, create_parents):
    file_path = Path(path)
    if folder:
        file_path.mkdir(parents = create_parents, exist_ok = False)
        return
    if create_parents: file_path.parent.mkdir(parents = True, exist_ok = True)
    file_path.touch(exist_ok = False)

def _delete_file(path):
    file_path = Path(path)
    if file_path.is_symlink():
        file_path.unlink()
    elif file_path.is_dir(): shutil.rmtree(file_path)
    else: file_path.unlink()

def _destination_path(source_path, destination_path):
    if destination_path.is_dir(): return destination_path / source_path.name
    return destination_path

def _validate_destination(destination_path, source_path, overwrite):
    if not destination_path.exists() and not destination_path.is_symlink(): return
    if overwrite and not source_path.is_dir() and destination_path.is_file() and not destination_path.is_symlink():
        return
    raise FileExistsError(f"The destination path \"{destination_path}\" already exists.")

def _is_within_directory(path, directory):
    try: path.resolve().relative_to(directory.resolve())
    except ValueError: return False
    return True

def _copy_file(path, destination, overwrite = False):
    source_path = Path(path)
    if not source_path.exists() and not source_path.is_symlink():
        raise FileNotFoundError(f"The source path \"{path}\" could not be found.")
    destination_path = _destination_path(source_path, Path(destination))
    _validate_destination(destination_path, source_path, overwrite)
    if source_path.is_dir():
        if _is_within_directory(destination_path, source_path):
            raise ValueError("A folder cannot be copied into itself.")
        shutil.copytree(source_path, destination_path)
    else: shutil.copy2(source_path, destination_path)

def _move_file(path, destination, overwrite = False):
    source_path = Path(path)
    if not source_path.exists() and not source_path.is_symlink():
        raise FileNotFoundError(f"The source path \"{path}\" could not be found.")
    destination_path = _destination_path(source_path, Path(destination))
    _validate_destination(destination_path, source_path, overwrite)
    if source_path.is_dir() and _is_within_directory(destination_path, source_path):
        raise ValueError("A folder cannot be moved into itself.")
    shutil.move(str(source_path), str(destination_path))