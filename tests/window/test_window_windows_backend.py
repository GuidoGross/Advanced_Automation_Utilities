from advanced_automation_utilities.exceptions import WindowNotFoundError
import advanced_automation_utilities.backend.windows.window._window as window_backend
import pytest

def test_window_backend_finds_and_operates_on_exact_visible_window_titles(fake_windows_apis):
    user32, _ = fake_windows_apis
    assert window_backend._get_active_window_title() == "wanted"
    user32.active_window = 0
    assert window_backend._get_active_window_title() == ""
    window_backend._resize_window("wanted", 11.8, 12.2)
    window_backend._move_window("wanted", -3.8, 4.8)
    window_backend._minimize_window("wanted")
    window_backend._restore_window("wanted")
    window_backend._activate_window("wanted")
    window_backend._maximize_window("wanted")
    window_backend._close_window("wanted")
    assert user32.calls == [
        ("set_window_position", 2, 0, 0, 11, 12, window_backend._KEEP_WINDOW_POSITION),
        ("set_window_position", 2, -3, 4, 0, 0, window_backend._KEEP_WINDOW_SIZE),
        ("show_window", 2, window_backend._MINIMIZE_WINDOW),
        ("show_window", 2, window_backend._RESTORE_WINDOW),
        ("activate_window", 2),
        ("show_window", 2, window_backend._MAXIMIZE_WINDOW),
        ("post_message", 2, window_backend._WINDOW_MESSAGE_CLOSE, 0, 0)
    ]

def test_window_backend_activation_restores_a_minimized_window(fake_windows_apis):
    user32, _ = fake_windows_apis
    user32.window_iconic = True
    window_backend._activate_window("wanted")
    assert user32.calls == [("show_window", 2, window_backend._RESTORE_WINDOW), ("activate_window", 2)]

def test_window_backend_operations_call_ensure_dpi_aware(monkeypatch):
    dpi_calls = []
    monkeypatch.setattr(window_backend, "_ensure_dpi_aware", lambda: dpi_calls.append("dpi"))
    monkeypatch.setattr(window_backend, "_find_window", lambda title: 1_234)
    monkeypatch.setattr(window_backend._user32, "SetWindowPos", lambda *args: 1)
    window_backend._resize_window("title", 800, 600)
    window_backend._move_window("title", 100, 200)
    assert dpi_calls == ["dpi", "dpi"]

def test_window_backend_reports_missing_or_unavailable_windows(fake_windows_apis):
    user32, _ = fake_windows_apis
    with pytest.raises(WindowNotFoundError): window_backend._activate_window("Wanted")
    user32.enum_windows_result = False
    with pytest.raises(OSError, match = "enumerate"): window_backend._resize_window("absent", 1, 2)

@pytest.mark.parametrize(
    "operation, result_attribute, message",
    [
        (lambda: window_backend._activate_window("wanted"), "foreground_result", "activate"),
        (lambda: window_backend._resize_window("wanted", 1, 2), "window_position_result", "resize"),
        (lambda: window_backend._move_window("wanted", 1, 2), "window_position_result", "move"),
        (lambda: window_backend._close_window("wanted"), "post_message_result", "close")
    ]
)
def test_window_backend_reports_failed_window_operations(
    operation, result_attribute, message, fake_windows_apis
):
    user32, _ = fake_windows_apis
    setattr(user32, result_attribute, False)
    with pytest.raises(OSError, match = message): operation()