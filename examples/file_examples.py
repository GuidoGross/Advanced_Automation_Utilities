import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import File
from pathlib import Path
from tempfile import TemporaryDirectory
from tui_utilities import (
    set_window_title, maximize_window, menu, confirm_exit, header, print, wait_for_key
)

def main():
    set_window_title("File Test")
    maximize_window()
    while True:
        selection = menu(
            title = "File Test",
            options = {
                "1": "Create a file and folder",
                "2": "Copy a file",
                "3": "Move a file",
                "4": "Open a file",
                "5": "Delete a file and folder",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_create_file_and_folder()
            case "2": test_copy_file()
            case "3": test_move_file()
            case "4": test_open_file()
            case "5": test_delete_file_and_folder()
            case "E": confirm_exit()

def test_create_file_and_folder():
    with TemporaryDirectory() as temporary_directory:
        header("Create a file and folder")
        file = File()
        root_path = Path(temporary_directory) / "created"
        file_path = root_path / "report.txt"
        folder_path = root_path / "archive"
        file.create(path = str(file_path), create_parents = True)
        file.create(path = str(folder_path), folder = True)
        print([("File:", {"bold": True}), ( str(file_path), {"color": "#00bfff"})])
        print([("Folder:", {"bold": True}), ( str(folder_path), {"color": "#00bfff"})])
        wait_for_key()

def test_copy_file():
    with TemporaryDirectory() as temporary_directory:
        header("Copy a file")
        file = File()
        root_path = Path(temporary_directory)
        source_path = root_path / "report.txt"
        copied_path = root_path / "report-copy.txt"
        source_path.write_text("File copy example", encoding = "utf-8")
        file.copy(path = str(source_path), destination = str(copied_path))
        print([("Copied to:", {"bold": True}), (f" {str(copied_path)}", {"color": "#00bfff"})])
        wait_for_key()

def test_move_file():
    with TemporaryDirectory() as temporary_directory:
        header("Move a file")
        file = File()
        root_path = Path(temporary_directory)
        source_path = root_path / "report.txt"
        destination_path = root_path / "archive" / "moved-report.txt"
        source_path.write_text("File move example", encoding = "utf-8")
        destination_path.parent.mkdir()
        file.move(path = str(source_path), destination = str(destination_path))
        print([("Moved to:", {"bold": True}), (f" {str(destination_path)}", {"color": "#00bfff"})])
        wait_for_key()

def test_open_file():
    with TemporaryDirectory() as temporary_directory:
        header("Open a temporary report")
        file = File()
        path = Path(temporary_directory) / "report.txt"
        path.write_text("File open example", encoding = "utf-8")
        file.open(path = str(path))
        print([("File opened:", {"bold": True}), (f" {str(path)}", {"color": "#00bfff"})])
        wait_for_key()

def test_delete_file_and_folder():
    with TemporaryDirectory() as temporary_directory:
        header("Delete a file and folder")
        file = File()
        root_path = Path(temporary_directory)
        folder_path = root_path / "archive"
        nested_file_path = folder_path / "nested" / "report.txt"
        standalone_file_path = root_path / "temporary.txt"
        nested_file_path.parent.mkdir(parents = True)
        nested_file_path.write_text("Folder deletion example", encoding = "utf-8")
        standalone_file_path.write_text("File deletion example", encoding = "utf-8")
        file.delete(path = str(folder_path))
        file.delete(path = str(standalone_file_path))
        print([
            ("Deleted file:", {"bold": True}), (f" {str(standalone_file_path)}", {"color": "#00bfff"})
        ])
        print([("Deleted folder:", {"bold": True}), (f" {str(folder_path)}", {"color": "#00bfff"})])
        wait_for_key()

if __name__ == "__main__": main()