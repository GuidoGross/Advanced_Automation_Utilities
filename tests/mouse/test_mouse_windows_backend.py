import advanced_automation_utilities.backend.windows.mouse._cursor as cursor_backend
import advanced_automation_utilities.backend.windows.mouse._mouse_input as mouse_input_backend
from types import SimpleNamespace
import ctypes
import pytest

class _MouseUser32:
    def __init__(self):
        self.sent_inputs = []
        self.cursor_position = (17, -4)
        self.set_positions = []

    def SendInput(self, count, pointer, size):
        array_type = mouse_input_backend._Input * count
        address = ctypes.cast(pointer, ctypes.c_void_p).value
        assert address is not None
        inputs = array_type.from_address(address)
        self.sent_inputs.extend(
            (
                item.mouse_input.flags,
                ctypes.c_long(item.mouse_input.mouse_data).value,
                item.mouse_input.delta_x,
                item.mouse_input.delta_y
            )
            for item in inputs
        )
        return count

    def GetCursorPos(self, pointer):
        point = ctypes.cast(pointer, ctypes.POINTER(cursor_backend._Point)).contents
        point.x, point.y = self.cursor_position

    def SetCursorPos(self, x, y):
        self.set_positions.append((x, y))
        return 1

def test_mouse_backend_translates_every_supported_command(monkeypatch):
    user32 = _MouseUser32()
    monkeypatch.setattr(mouse_input_backend, "_user32", user32)
    monkeypatch.setattr(cursor_backend, "_user32", user32)
    for button in ("left", "right", "middle"): mouse_input_backend._mouse_down(button)
    for button in ("left", "right", "middle"): mouse_input_backend._mouse_up(button)
    with pytest.raises(KeyError): mouse_input_backend._mouse_down("unsupported")
    with pytest.raises(KeyError): mouse_input_backend._mouse_up("unsupported")
    assert cursor_backend._get_cursor_position() == (17, -4)
    cursor_backend._set_cursor_position(3.9, -2.8)
    for direction in ("up", "down", "right", "left"): mouse_input_backend._scroll(4.9, direction)
    with pytest.raises(KeyError): mouse_input_backend._scroll(4.9, "unsupported")
    assert user32.sent_inputs == [
        (mouse_input_backend._LEFT_BUTTON_DOWN, 0, 0, 0),
        (mouse_input_backend._RIGHT_BUTTON_DOWN, 0, 0, 0),
        (mouse_input_backend._MIDDLE_BUTTON_DOWN, 0, 0, 0),
        (mouse_input_backend._LEFT_BUTTON_UP, 0, 0, 0),
        (mouse_input_backend._RIGHT_BUTTON_UP, 0, 0, 0),
        (mouse_input_backend._MIDDLE_BUTTON_UP, 0, 0, 0),
        (mouse_input_backend._WHEEL, 4, 0, 0),
        (mouse_input_backend._WHEEL, -4, 0, 0),
        (mouse_input_backend._HORIZONTAL_WHEEL, 4, 0, 0),
        (mouse_input_backend._HORIZONTAL_WHEEL, -4, 0, 0)
    ]
    assert user32.set_positions == [(3, -2)]

def test_mouse_cursor_position_calls_ensure_dpi_aware(monkeypatch):
    dpi_calls = []
    monkeypatch.setattr(cursor_backend, "_ensure_dpi_aware", lambda: dpi_calls.append("dpi"))
    user32 = _MouseUser32()
    monkeypatch.setattr(cursor_backend, "_user32", user32)
    cursor_backend._get_cursor_position()
    cursor_backend._set_cursor_position(10, 20)
    assert dpi_calls == ["dpi", "dpi"]

def test_mouse_send_input_error_raises_winerror(monkeypatch):
    failing_user32 = SimpleNamespace(SendInput = lambda count, pointer, size: 0)
    monkeypatch.setattr(mouse_input_backend, "_user32", failing_user32)
    monkeypatch.setattr(mouse_input_backend.ctypes, "get_last_error", lambda: 5)
    with pytest.raises(OSError): mouse_input_backend._mouse_down("left")

def test_mouse_set_cursor_position_error_raises_winerror(monkeypatch):
    failing_user32 = SimpleNamespace(SetCursorPos = lambda x, y: 0)
    monkeypatch.setattr(cursor_backend, "_user32", failing_user32)
    monkeypatch.setattr(cursor_backend.ctypes, "get_last_error", lambda: 5)
    with pytest.raises(OSError): cursor_backend._set_cursor_position(10, 20)