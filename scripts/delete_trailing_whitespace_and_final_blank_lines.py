from tui_utilities import header, print, decimal_format
from pathlib import Path
import time
import sys
import subprocess
import os

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def main():
    start_time = time.perf_counter()
    header("Trailing Whitespace and Final Blank Lines Cleanup")
    changed_paths = []
    changed_files = {}
    file_names = sys.argv[1:] or _project_file_names()
    if file_names is None: return 1
    for file_name in file_names:
        file_path = Path(file_name)
        if not file_path.is_absolute(): file_path = PROJECT_ROOT / file_path
        if file_path.is_symlink() or not file_path.is_file(): continue
        relative_path = file_path.relative_to(PROJECT_ROOT)
        try: original_content = file_path.read_bytes()
        except OSError as error:
            print([
                ("Could not read file:", {"bold": True}), (f" {file_path}. {error}", {})
            ], color = "#ff0000")
            return 1
        if not _is_text_content(original_content): continue
        cleaned_content, changed_lines, removed_lines = _clear_content(original_content)
        if cleaned_content == original_content: continue
        try: file_path.write_bytes(cleaned_content)
        except OSError as error:
            print([
                ("Could not clean file:", {"bold": True}), (f" {file_path}. {error}", {})
            ], color = "#ff0000")
            return 1
        relative_path = str(relative_path)
        changed_paths.append(relative_path)
        changed_files[relative_path] = (changed_lines, removed_lines)
    if changed_paths:
        result = subprocess.run(["git", "add", "--", *changed_paths], cwd = PROJECT_ROOT, check = False)
        if result.returncode:
            print(
                f"Could not stage cleaned files (exit code: {result.returncode}).",
                color = "#ff0000",
                bold = True
            )
            return result.returncode
        file_word = "file" if len(changed_paths) == 1 else "files"
        print(f"Cleaned {len(changed_paths)} {file_word}:", bold = True)
        _print_changed_files(changed_files)
    else:
        print("No trailing whitespace or final blank lines found.", color = "#00ff00", bold = True)
        return 0
    duration = (time.perf_counter() - start_time) * 1000
    print([
        ("Cleanup completed in:", {"bold": True}), (f" {decimal_format(duration, decimals = 0)}ms", {})
    ], color = "#00ff00")
    return 0

def _project_file_names():
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd = PROJECT_ROOT,
        stdout = subprocess.PIPE,
        stderr = subprocess.PIPE,
        check = False
    )
    if result.returncode:
        error_message = result.stderr.decode("utf-8", errors = "replace").strip()
        print([
            ("Could not list project files:", {"bold": True}), (f" {error_message}", {})
        ], color = "#ff0000")
        return None
    return [
        os.fsdecode(file_name)
        for file_name in result.stdout.split(b"\0")
        if file_name and (PROJECT_ROOT / os.fsdecode(file_name)).is_file()
    ]

def _is_text_content(content):
    if b"\0" in content: return False
    try: content.decode("utf-8")
    except UnicodeDecodeError: return False
    return True

def _strip_line_ending(line):
    if line.endswith(b"\r\n"): return line[:-2]
    if line.endswith((b"\r", b"\n")): return line[:-1]
    return line

def _clear_content(content):
    lines = content.splitlines(keepends = True)
    cleaned_lines = []
    changed_line_numbers = []
    for line_number, line in enumerate(lines, start = 1):
        line_content = _strip_line_ending(line)
        line_ending = line[len(line_content):]
        cleaned_line_content = line_content.rstrip(b" \t\v\f")
        if cleaned_line_content != line_content: changed_line_numbers.append(line_number)
        cleaned_lines.append(cleaned_line_content + line_ending)
    removed_lines = []
    while cleaned_lines and not _strip_line_ending(cleaned_lines[-1]):
        removed_lines.append((len(cleaned_lines), "final blank line"))
        cleaned_lines.pop()
    if cleaned_lines:
        final_line_content = _strip_line_ending(cleaned_lines[-1])
        if final_line_content != cleaned_lines[-1]:
            cleaned_lines[-1] = final_line_content
            removed_lines.append((len(cleaned_lines), "final newline"))
    removed_lines.sort()
    removed_blank_line_numbers = {
        line_number for line_number, removal in removed_lines if removal == "final blank line"
    }
    changed_line_numbers = [
        line_number
        for line_number in changed_line_numbers
        if line_number not in removed_blank_line_numbers
    ]
    return b"".join(cleaned_lines), changed_line_numbers, removed_lines

def _print_changed_files(changed_files):
    for file_name, (changed_lines, removed_lines) in changed_files.items():
        print(f"  - {file_name}", bold = True)
        for line_number in changed_lines:
            print(f"    - Line {line_number}: trailing whitespace removed")
        for line_number, removal in removed_lines:
            print(f"    - Line {line_number}: {removal} removed", color = "#ff0000")

if __name__ == "__main__": raise SystemExit(main())