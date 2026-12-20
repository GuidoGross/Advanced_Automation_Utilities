import advanced_automation_utilities.backend.windows.screen._screen as screen_backend
import advanced_automation_utilities.backend.windows.screen._screen_capture as screen_capture_backend
import advanced_automation_utilities.backend.windows.screen._image_search as image_search_backend
import advanced_automation_utilities.backend.windows.screen._text_recognition as text_recognition_backend
import advanced_automation_utilities.backend.windows.screen._highlight_rectangles as highlight_module
from types import SimpleNamespace
import ctypes
import pytest
import numpy
import cv2

class _Capture:
    def __init__(self, monitors, screenshot = None):
        self.monitors = monitors
        self.screenshot = screenshot if screenshot is not None else object()
        self.grabs = []

    def __enter__(self): return self

    def __exit__(self, *_): return False

    def grab(self, screen):
        self.grabs.append(screen)
        return self.screenshot

def test_screen_backend_reads_pixels_work_areas_and_screenshots(monkeypatch):
    pixel_calls = []
    screenshot = SimpleNamespace(pixel = lambda x, y: pixel_calls.append((x, y)) or (10, 20, 50))
    capture = _Capture([
        {"left": -10, "top": 20, "width": 100, "height": 50},
        {"left": 100, "top": 200, "width": 800, "height": 600}
    ], screenshot)

    def set_work_area(_, __, pointer, ___):
        rectangle = ctypes.cast(pointer, ctypes.POINTER(screen_backend.ctypes.wintypes.RECT)).contents
        rectangle.left, rectangle.top, rectangle.right, rectangle.bottom = (1, 2, 30, 40)

    user32 = SimpleNamespace(SystemParametersInfoW = set_work_area)
    monkeypatch.setattr(screen_backend.mss, "MSS", lambda: capture)
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    monkeypatch.setattr(screen_backend, "_user32", user32)
    assert screen_backend._get_screen_resolution() == (800, 600)
    assert screen_backend._get_pixel_color(0, 20) == (10, 20, 50)
    assert capture.grabs[-1] == {"left": 0, "top": 20, "width": 1, "height": 1}
    assert pixel_calls == [(0, 0)]
    with pytest.raises(ValueError): screen_backend._get_pixel_color(-11, 20)
    with pytest.raises(ValueError): screen_backend._get_pixel_color(0, 70)
    assert screen_backend._get_work_area() == (1, 2, 30, 40)
    screenshot = screen_capture_backend._take_screenshot(monitor_index = 1)
    assert screenshot is capture.screenshot
    assert capture.grabs[-1] == capture.monitors[1]
    screen_capture_backend._take_screenshot(region = (1.2, 2.8, 10.9, 20.1))
    assert capture.grabs[-1] == {"left": 1, "top": 2, "width": 9, "height": 17}

@pytest.mark.parametrize("fail", [False, True])
def test_screen_capture_temporarily_hides_highlights(monkeypatch, fail):
    visible_windows = {123}

    class Capture(_Capture):
        def grab(self, screen):
            assert visible_windows == set()
            if fail: raise RuntimeError("Capture failed.")
            return super().grab(screen)

    capture = Capture([{"left": 0, "top": 0, "width": 1, "height": 1}])
    monkeypatch.setattr(highlight_module, "_ACTIVE_HIGHLIGHT_WINDOWS", {123})
    monkeypatch.setattr(highlight_module, "_show_window", lambda handle, command: (
        visible_windows.discard(handle)
        if command == highlight_module._HIDE_WINDOW else visible_windows.add(handle)
    ))
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    if fail:
        with pytest.raises(RuntimeError, match = "Capture failed"):
            screen_capture_backend._take_screenshot()
    else: assert screen_capture_backend._take_screenshot() is capture.screenshot
    assert visible_windows == {123}

@pytest.mark.parametrize("file_name", ["screen.png", "captura_ñ_日本.png"])
def test_screen_backend_saves_screenshots_with_any_file_name(file_name, tmp_path, monkeypatch):
    pixels = numpy.full((4, 6, 4), (30, 20, 10, 255), numpy.uint8)
    capture = _Capture([{"left": 0, "top": 0, "width": 6, "height": 4}], pixels)
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    screen_capture_backend._take_screenshot(save_path = str(tmp_path / file_name))
    assert [path.name for path in tmp_path.iterdir()] == [file_name]
    encoded_image = numpy.frombuffer((tmp_path / file_name).read_bytes(), numpy.uint8)
    assert (cv2.imdecode(encoded_image, cv2.IMREAD_COLOR) == pixels[:, :, :3]).all()

def test_screen_backend_reports_a_missing_screenshot_folder(tmp_path, monkeypatch):
    capture = _Capture(
        [{"left": 0, "top": 0, "width": 6, "height": 4}], numpy.zeros((4, 6, 4), numpy.uint8)
    )
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    with pytest.raises(FileNotFoundError):
        screen_capture_backend._take_screenshot(save_path = str(tmp_path / "missing" / "screen.png"))

def test_screen_backend_reports_a_screenshot_that_cannot_be_encoded(tmp_path, monkeypatch):
    capture = _Capture(
        [{"left": 0, "top": 0, "width": 6, "height": 4}], numpy.zeros((4, 6, 4), numpy.uint8)
    )
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    monkeypatch.setattr(screen_capture_backend.cv2, "imencode", lambda *_arguments: (False, None))
    with pytest.raises(OSError, match = "Could not encode the screenshot"):
        screen_capture_backend._take_screenshot(save_path = str(tmp_path / "screen.png"))
    assert list(tmp_path.iterdir()) == []

def test_screen_backend_adjusts_coordinates_for_regions_and_monitors(monkeypatch):
    capture = _Capture([
        {"left": 0, "top": 0, "width": 1, "height": 1}, {"left": 100, "top": 200, "width": 1, "height": 1}
    ])
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    assert screen_capture_backend._adjust_coordinates_for_region(1.9, 2.1, (10, 20, 30, 40)) == (11, 22)
    assert screen_capture_backend._adjust_coordinates_for_region(1.9, 2.1, None, 1) == (101, 202)
    assert screen_capture_backend._adjust_coordinates_for_region(1.9, 2.1, None) == (1, 2)

@pytest.fixture
def screen_with_two_objects(tmp_path, monkeypatch):
    image = numpy.full((200, 400, 3), 255, numpy.uint8)
    cv2.circle(image, (100, 50), 20, (40, 90, 200), -1)
    image = cv2.GaussianBlur(image, (9, 9), 0)
    template = image[20:80, 70:130].copy()
    image[120:180, 270:330] = template
    image[130:140, 280:290] = (200, 200, 200)
    image_path = tmp_path / "template.png"
    image_path.write_bytes(cv2.imencode(".png", template)[1])
    monkeypatch.setattr(
        image_search_backend, "_take_screenshot", lambda *_: cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    )
    return str(image_path)

@pytest.mark.parametrize(
    "match_limit, expected_result",
    [(None, [(100, 50), (300, 150)]), (5, [(100, 50), (300, 150)]), (1, (100, 50))],
    ids = ["unlimited", "more-than-found", "best"]
)
def test_screen_backend_returns_each_object_once_from_best_to_worst(
    match_limit, expected_result, screen_with_two_objects
):
    result = image_search_backend._locate_image(screen_with_two_objects, None, 0, 0.8, match_limit)
    assert result == expected_result

def test_screen_backend_highlights_matches_and_reports_missing_or_invalid_images(
    screen_with_two_objects, tmp_path, monkeypatch
):
    highlighted_rectangles = []
    monkeypatch.setattr(image_search_backend, "_highlight_rectangles", highlighted_rectangles.extend)
    image_search_backend._locate_image(screen_with_two_objects, (5, 10, 405, 210), 0, 0.8, None, True)
    assert highlighted_rectangles == [(75, 30, 135, 90), (275, 130, 335, 190)]
    invalid_image_path = tmp_path / "invalid.png"
    invalid_image_path.write_bytes(b"not a real image")
    with pytest.raises(ValueError, match = "Failed to read image"):
        image_search_backend._locate_image(str(invalid_image_path), None, 0, 0.9, 1)
    monkeypatch.setattr(
        image_search_backend, "_take_screenshot", lambda *_: numpy.random.default_rng(0).integers(
            0, 255, (200, 400, 4), numpy.uint8
        )
    )
    assert image_search_backend._locate_image(screen_with_two_objects, None, 0, 0.9, 1) == (None, None)
    assert image_search_backend._locate_image(screen_with_two_objects, None, 0, 0.9, None) == []

def test_highlight_rectangles_runs_asynchronously_and_blinks_unfilled_outlines(monkeypatch):
    elapsed_milliseconds = [0]
    root_calls = []
    rectangle_calls = []
    rectangle_states = []
    callbacks = []
    root_destroyed = []
    root_quit = []
    window_styles = []
    window_handles = []
    threads = []

    class FakeRoot:
        def overrideredirect(self, value): root_calls.append(("overrideredirect", value))

        def attributes(self, *arguments): root_calls.append(("attributes", arguments))

        def wm_attributes(self, *arguments): root_calls.append(("wm_attributes", arguments))

        def configure(self, **arguments): root_calls.append(("configure", arguments))

        def geometry(self, value): root_calls.append(("geometry", value))

        def update_idletasks(self): root_calls.append(("update_idletasks",))

        def wm_frame(self): return "0x7b"

        def deiconify(self): root_calls.append(("deiconify",))

        def quit(self): root_quit.append(True)

        def after(self, delay, callback): callbacks.append((delay, callback))

        def mainloop(self):
            while callbacks and not root_quit:
                delay, callback = callbacks.pop(0)
                elapsed_milliseconds[0] += delay
                callback()

        def destroy(self): root_destroyed.append(True)

    class FakeCanvas:
        def pack(self, **arguments): root_calls.append(("pack", arguments))

        def create_rectangle(self, *arguments, **keyword_arguments):
            rectangle_calls.append((arguments, keyword_arguments))
            return len(rectangle_calls)

        def itemconfigure(self, rectangle_id, **arguments):
            rectangle_states.append((rectangle_id, arguments["state"]))

    class FakeThread:
        def __init__(self, target, args, daemon):
            self.target = target
            self.args = args
            self.daemon = daemon

        def start(self): threads.append(self)

    root = FakeRoot()
    canvas = FakeCanvas()
    monkeypatch.setattr(
        highlight_module,
        "tkinter",
        SimpleNamespace(Tk = lambda: root, Canvas = lambda *args, **kwargs: canvas)
    )
    monkeypatch.setattr(highlight_module, "threading", SimpleNamespace(Thread = FakeThread))
    monkeypatch.setattr(highlight_module, "_get_window_long", lambda *args: 0)

    def set_window_long(window, index, style):
        assert index == highlight_module._EXTENDED_WINDOW_STYLE_INDEX
        window_handles.append(window)
        window_styles.append(style)
        return 0

    monkeypatch.setattr(highlight_module, "_set_window_long", set_window_long)
    highlight_module._highlight_rectangles([(100, 200, 130, 240), (120, 210, 150, 260)])
    assert len(threads) == 1
    assert threads[0].daemon is True
    assert root_calls == []
    threads[0].target(*threads[0].args)
    assert ("geometry", "50x60+100+200") in root_calls
    assert rectangle_calls == [
        ((0, 0, 30, 40), {"outline": "#00ff00", "fill": "", "width": 3}),
        ((20, 10, 50, 60), {"outline": "#00ff00", "fill": "", "width": 3})
    ]
    assert any(state == "hidden" for _, state in rectangle_states)
    assert rectangle_states[-1] == (2, "normal")
    assert elapsed_milliseconds[0] == 2_500
    assert root_quit == [True]
    assert root_destroyed == [True]
    assert window_handles == [123]
    assert window_styles == [
        highlight_module._TRANSPARENT_WINDOW_STYLE
        | highlight_module._TOOL_WINDOW_STYLE
        | highlight_module._LAYERED_WINDOW_STYLE
        | highlight_module._NO_ACTIVATE_WINDOW_STYLE
    ]

def test_highlight_rectangles_destroys_the_window_when_tk_mainloop_fails(monkeypatch):
    root_destroyed = []

    class FakeRoot:
        def overrideredirect(self, value): pass

        def attributes(self, *arguments): pass

        def wm_attributes(self, *arguments): pass

        def configure(self, **arguments): pass

        def geometry(self, value): pass

        def update_idletasks(self): pass

        def wm_frame(self): return "0x7b"

        def deiconify(self): pass

        def quit(self): pass

        def after(self, delay, callback): pass

        def mainloop(self): raise RuntimeError("Tk event loop failed.")

        def destroy(self): root_destroyed.append(True)

    class FakeCanvas:
        def pack(self, **arguments): pass

        def create_rectangle(self, *arguments, **keyword_arguments): return 1

    monkeypatch.setattr(
        highlight_module,
        "tkinter",
        SimpleNamespace(Tk = FakeRoot, Canvas = lambda *args, **kwargs: FakeCanvas())
    )
    monkeypatch.setattr(highlight_module, "_set_window_click_through", lambda window: None)
    with pytest.raises(RuntimeError, match = "Tk event loop failed"):
        highlight_module._show_highlight_rectangles([(0, 0, 10, 10)])
    assert root_destroyed == [True]

def test_highlight_rectangles_returns_without_creating_a_window_when_empty():
    assert highlight_module._highlight_rectangles([]) is None

def test_set_window_click_through_surfaces_get_style_failures(monkeypatch):
    monkeypatch.setattr(highlight_module.ctypes, "set_last_error", lambda error: None)
    monkeypatch.setattr(highlight_module.ctypes, "get_last_error", lambda: 5)
    monkeypatch.setattr(highlight_module, "_get_window_long", lambda *args: 0)
    set_calls = []
    monkeypatch.setattr(highlight_module, "_set_window_long", lambda *args: set_calls.append(args))
    with pytest.raises(OSError): highlight_module._set_window_click_through(123)
    assert set_calls == []

def test_set_window_click_through_surfaces_set_style_failures(monkeypatch):
    errors = iter((0, 5))
    monkeypatch.setattr(highlight_module.ctypes, "set_last_error", lambda error: None)
    monkeypatch.setattr(highlight_module.ctypes, "get_last_error", lambda: next(errors))
    monkeypatch.setattr(highlight_module, "_get_window_long", lambda *args: 1)
    monkeypatch.setattr(highlight_module, "_set_window_long", lambda *args: 0)
    with pytest.raises(OSError): highlight_module._set_window_click_through(123)

def test_screen_backend_accounts_for_monitor_offsets_when_adjusting_coordinates(monkeypatch):
    capture = _Capture([
        {"left": -1_920, "top": 0, "width": 3_840, "height": 1_080},
        {"left": -1_920, "top": 0, "width": 1_920, "height": 1_080}
    ])
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    assert image_search_backend._adjust_coordinates_for_region(
        100, 50, region = None, monitor_index = 1
    ) == (-1_820, 50)

def test_screen_backend_runs_ocr_with_fake_winrt_objects(monkeypatch):
    screenshot = SimpleNamespace(width = 2, height = 3)
    copied_buffers = []
    written_bytes = []
    result = object()

    class FakeBitmap:
        def __init__(self, *arguments): self.arguments = arguments

        def copy_from_buffer(self, buffer): copied_buffers.append(buffer)

    class FakeWriter:
        def write_bytes(self, data): written_bytes.append(data)

        def detach_buffer(self): return "buffer"

    class FakeImage:
        def tobytes(self): return b"pixels"

    class FakeEngine:
        async def recognize_async(self, bitmap):
            assert isinstance(bitmap, FakeBitmap)
            return result

    engine = FakeEngine()
    fake_numpy = SimpleNamespace(uint8 = object(), array = lambda *_, **__: FakeImage())
    monkeypatch.setattr(text_recognition_backend, "numpy", fake_numpy)
    monkeypatch.setattr(text_recognition_backend, "_take_screenshot", lambda *_: screenshot)
    monkeypatch.setattr(text_recognition_backend, "SoftwareBitmap", FakeBitmap)
    monkeypatch.setattr(text_recognition_backend, "BitmapPixelFormat", SimpleNamespace(BGRA8 = "bgra8"))
    monkeypatch.setattr(
        text_recognition_backend, "BitmapAlphaMode", SimpleNamespace(PREMULTIPLIED = "premultiplied")
    )
    monkeypatch.setattr(text_recognition_backend, "DataWriter", FakeWriter)
    monkeypatch.setattr(
        text_recognition_backend,
        "OcrEngine",
        SimpleNamespace(try_create_from_user_profile_languages = lambda: engine)
    )
    assert text_recognition_backend._run_ocr_on_region((0, 0, 1, 1), 0) is result
    assert written_bytes == [b"pixels"]
    assert copied_buffers == ["buffer"]
    monkeypatch.setattr(
        text_recognition_backend,
        "OcrEngine",
        SimpleNamespace(try_create_from_user_profile_languages = lambda: None)
    )
    with pytest.raises(SystemError, match = "OCR engine"): text_recognition_backend._run_ocr_on_region()