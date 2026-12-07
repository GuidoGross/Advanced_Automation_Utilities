import advanced_automation_utilities.backend.windows.clipboard._clipboard as _clipboard_backend
import advanced_automation_utilities.backend.windows.window._window as _window_backend
import advanced_automation_utilities.backend.windows.power._power as _power_backend
import ctypes
from hypothesis import settings, HealthCheck
import os
import pytest

settings.register_profile(
    "development",
    max_examples = 25,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.register_profile(
    "pre_commit",
    max_examples = 100,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.register_profile(
    "post_commit",
    max_examples = 1000,
    deadline = None,
    suppress_health_check = [HealthCheck.function_scoped_fixture]
)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "development"))

class _FakeSystemUser32:
    def __init__(self):
        self.windows = {
            1: ("near match", True), 2: ("wanted", True), 3: ("wanted", False), 4: ("", True)
        }
        self.active_window = 2
        self.clipboard_handle = 0
        self.clipboard_data = {}
        self.clipboard_formats = []
        self.registered_formats = {}
        self.next_format_id = 0xC000
        self.clipboard_open = False
        self.open_clipboard_results = [True]
        self.create_window_result = 99
        self.empty_clipboard_result = True
        self.set_clipboard_result = True
        self.enum_windows_result = True
        self.foreground_result = True
        self.window_position_result = True
        self.post_message_result = True
        self.window_iconic = False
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
        self.clipboard_data.clear()
        self.clipboard_formats.clear()
        return self.empty_clipboard_result

    def GetClipboardData(self, clipboard_format):
        self.calls.append(("get_clipboard_data", clipboard_format))
        if clipboard_format in self.clipboard_data: return self.clipboard_data[clipboard_format]
        if not self.clipboard_data and clipboard_format == 13: return self.clipboard_handle
        return 0

    def SetClipboardData(self, clipboard_format, memory_handle):
        self.calls.append(("set_clipboard_data", clipboard_format, memory_handle))
        if not self.set_clipboard_result: return 0
        self.clipboard_handle = memory_handle
        self.clipboard_data[clipboard_format] = memory_handle
        if clipboard_format not in self.clipboard_formats:
            self.clipboard_formats.append(clipboard_format)
        return memory_handle

    def EnumClipboardFormats(self, previous_format):
        if not self.clipboard_formats and self.clipboard_handle: return 13 if previous_format == 0 else 0
        if previous_format == 0: return self.clipboard_formats[0] if self.clipboard_formats else 0
        try: return self.clipboard_formats[self.clipboard_formats.index(previous_format) + 1]
        except (ValueError, IndexError): return 0

    def RegisterClipboardFormatW(self, format_name):
        if format_name not in self.registered_formats:
            self.next_format_id += 1
            self.registered_formats[format_name] = self.next_format_id
        return self.registered_formats[format_name]

    def GetClipboardFormatNameW(self, format_id, format_buffer, buffer_size):
        for format_name, registered_id in self.registered_formats.items():
            if registered_id == format_id:
                format_buffer.value = format_name[:buffer_size - 1]
                return len(format_buffer.value)
        return 0

    def EnumWindows(self, callback, parameter):
        for window_handle in self.windows:
            if not callback(window_handle, parameter): return False
        return self.enum_windows_result

    def GetWindowTextLengthW(self, window_handle): return len(self.windows[window_handle][0])

    def GetWindowTextW(self, window_handle, buffer, buffer_size):
        buffer.value = self.windows[window_handle][0]
        return len(buffer.value)

    def IsWindowVisible(self, window_handle): return self.windows[window_handle][1]

    def GetForegroundWindow(self): return self.active_window

    def IsIconic(self, window_handle): return self.window_iconic

    def ShowWindow(self, window_handle, command):
        self.calls.append(("show_window", window_handle, command))
        return True

    def SetForegroundWindow(self, window_handle):
        self.calls.append(("activate_window", window_handle))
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

    def GlobalSize(self, handle):
        if handle not in self.memory: return 0
        return ctypes.sizeof(self.memory[handle])

    def GlobalFree(self, handle):
        self.freed_handles.append(handle)
        self.memory.pop(handle, None)
        return 0

    def store_text(self, text):
        self.next_handle += 1
        self.memory[self.next_handle] = ctypes.create_unicode_buffer(text)
        return self.next_handle

    def store_bytes(self, data):
        self.next_handle += 1
        self.memory[self.next_handle] = ctypes.create_string_buffer(data, len(data))
        return self.next_handle

@pytest.fixture
def fake_windows_apis(monkeypatch):
    kernel32 = _FakeSystemKernel32()
    user32 = _FakeSystemUser32()
    monkeypatch.setattr(_clipboard_backend, "_kernel32", kernel32)
    monkeypatch.setattr(_clipboard_backend, "_user32", user32)
    monkeypatch.setattr(_window_backend, "_user32", user32)
    monkeypatch.setattr(_power_backend, "_user32", user32)
    return user32, kernel32