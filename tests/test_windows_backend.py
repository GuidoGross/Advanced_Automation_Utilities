import advanced_automation_utilities.backend.windows.mouse._mouse as mouse_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard as keyboard_backend
import advanced_automation_utilities.backend.windows._windows_backend_utilities as windows_backend_utilities
from pathlib import Path
from types import SimpleNamespace
import ctypes
import os
import pytest

def test_windows_backend_platform_guard_rejects_non_windows(monkeypatch):
    modules = (
        ("backend/windows/mouse/_cursor.py", "advanced_automation_utilities.backend.windows.mouse"),
        ("backend/windows/mouse/_mouse_input.py", "advanced_automation_utilities.backend.windows.mouse"),
        (
            "backend/windows/keyboard/_keyboard_hook.py",
            "advanced_automation_utilities.backend.windows.keyboard"
        ),
        (
            "backend/windows/keyboard/_keyboard_input.py",
            "advanced_automation_utilities.backend.windows.keyboard"
        ),
        (
            "backend/windows/keyboard/_keyboard_layout.py",
            "advanced_automation_utilities.backend.windows.keyboard"
        ),
        (
            "backend/windows/keyboard/_keyboard_utilities.py",
            "advanced_automation_utilities.backend.windows.keyboard"
        ),
        (
            "backend/windows/screen/_image_search.py",
            "advanced_automation_utilities.backend.windows.screen"
        ),
        (
            "backend/windows/screen/_screen_capture.py",
            "advanced_automation_utilities.backend.windows.screen"
        ),
        ("backend/windows/screen/_screen.py", "advanced_automation_utilities.backend.windows.screen"),
        (
            "backend/windows/screen/_text_recognition.py",
            "advanced_automation_utilities.backend.windows.screen"
        ),
        ("backend/windows/sound/_play_audio.py", "advanced_automation_utilities.backend.windows.sound"),
        (
            "backend/windows/sound/_play_beep_sound.py",
            "advanced_automation_utilities.backend.windows.sound"
        ),
        (
            "backend/windows/sound/_play_system_sound.py",
            "advanced_automation_utilities.backend.windows.sound"
        ),
        ("backend/windows/sound/_speak.py", "advanced_automation_utilities.backend.windows.sound"),
        (
            "backend/windows/clipboard/_clipboard.py",
            "advanced_automation_utilities.backend.windows.clipboard"
        ),
        ("backend/windows/process/_process.py", "advanced_automation_utilities.backend.windows.process"),
        ("backend/windows/file/_file.py", "advanced_automation_utilities.backend.windows.file"),
        ("backend/windows/window/_window.py", "advanced_automation_utilities.backend.windows.window"),
        ("backend/windows/power/_power.py", "advanced_automation_utilities.backend.windows.power"),
        (
            "backend/windows/kill_switch/_kill_switch.py",
            "advanced_automation_utilities.backend.windows.kill_switch"
        ),
        (
            "backend/windows/timing/_waitable_timer.py",
            "advanced_automation_utilities.backend.windows.timing"
        ),
        ("backend/windows/_windows_backend_utilities.py", "advanced_automation_utilities.backend.windows")
    )
    items = []
    for relative_path, package in modules:
        path = Path(f"advanced_automation_utilities/{relative_path}")
        lines = []
        for line in path.read_text(encoding = "utf-8").splitlines():
            lines.append(line)
            if line.strip() == "_ensure_windows()": break
        items.append((str(path.resolve()), package, "\n".join(lines)))
    monkeypatch.setattr(os, "name", "posix")
    for file_path, package, header in items:
        with pytest.raises(NotImplementedError, match = "only supported on Windows"):
            exec(compile(header, file_path, "exec"), {"__package__": package})

def test_ensure_windows_raises_on_non_windows(monkeypatch):
    monkeypatch.setattr(windows_backend_utilities.os, "name", "posix")
    with pytest.raises(NotImplementedError, match = "only supported on Windows"):
        windows_backend_utilities._ensure_windows()

def test_screen_dpi_awareness_is_marked_initialized_when_api_fails(monkeypatch):
    monkeypatch.setattr(windows_backend_utilities, "_dpi_initialized", False)
    failing_user32 = SimpleNamespace(
        SetProcessDPIAware = lambda: (_ for _ in ()).throw(RuntimeError("no DPI API"))
    )
    monkeypatch.setattr(windows_backend_utilities, "_user32", failing_user32)
    windows_backend_utilities._ensure_dpi_aware()
    assert windows_backend_utilities._dpi_initialized is True

def test_windows_input_struct_size():
    expected_size = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
    assert ctypes.sizeof(mouse_backend._Input) == expected_size
    assert ctypes.sizeof(keyboard_backend._Input) == expected_size