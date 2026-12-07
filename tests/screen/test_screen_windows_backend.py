import advanced_automation_utilities.backend.windows.screen._screen as screen_backend
import advanced_automation_utilities.backend.windows.screen._screen_capture as screen_capture_backend
import advanced_automation_utilities.backend.windows.screen._image_search as image_search_backend
import advanced_automation_utilities.backend.windows.screen._text_recognition as text_recognition_backend
import advanced_automation_utilities.backend.windows.screen._highlight_rectangles as highlight_module
from types import SimpleNamespace
import ctypes
import pytest
import numpy
import io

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
    image_writes = []
    fake_numpy = SimpleNamespace(array = lambda value: "bgra")
    fake_cv2 = SimpleNamespace(
        COLOR_BGRA2BGR = 4,
        cvtColor = lambda image, conversion: f"bgr:{image}:{conversion}",
        imwrite = lambda path, image: image_writes.append((path, image))
    )
    monkeypatch.setattr(screen_capture_backend, "numpy", fake_numpy)
    monkeypatch.setattr(screen_capture_backend, "cv2", fake_cv2)
    assert screen_capture_backend._take_screenshot(save_path = "screen.png") is capture.screenshot
    assert image_writes == [("screen.png", "bgr:bgra:4")]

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
        if command == highlight_module._SW_HIDE else visible_windows.add(handle)
    ))
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    if fail:
        with pytest.raises(RuntimeError, match = "Capture failed"):
            screen_capture_backend._take_screenshot()
    else: assert screen_capture_backend._take_screenshot() is capture.screenshot
    assert visible_windows == {123}

def test_screen_backend_adjusts_coordinates_and_locates_image_without_real_files(monkeypatch):
    capture = _Capture([
        {"left": 0, "top": 0, "width": 1, "height": 1},
        {"left": 100, "top": 200, "width": 1, "height": 1}
    ])
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    assert image_search_backend._adjust_coordinates_for_region(1.9, 2.1, (10, 20, 30, 40)) == (11, 22)
    assert image_search_backend._adjust_coordinates_for_region(1.9, 2.1, None, 1) == (101, 202)
    assert image_search_backend._adjust_coordinates_for_region(1.9, 2.1, None) == (1, 2)
    template = numpy.zeros((4, 6, 3), dtype = numpy.uint8)
    result = numpy.array([[0.95, 0.91], [0.99, 0.92]])
    maximum = {"value": 0.95}
    fake_cv2 = SimpleNamespace(
        IMREAD_COLOR = 1,
        COLOR_BGRA2BGR = 2,
        TM_CCOEFF_NORMED = 3,
        imdecode = lambda image, flag: template,
        cvtColor = lambda image, flag: image,
        matchTemplate = lambda image, matched_template, algorithm: result,
        minMaxLoc = lambda matched_result: (0, maximum["value"], (0, 0), (3, 5))
    )
    monkeypatch.setattr(image_search_backend, "numpy", numpy)
    monkeypatch.setattr(image_search_backend, "cv2", fake_cv2)
    monkeypatch.setattr(
        image_search_backend, "open", lambda *_: io.BytesIO(b"not a real png"), raising = False
    )
    monkeypatch.setattr(image_search_backend, "_take_screenshot", lambda *_: object())
    monkeypatch.setattr(
        image_search_backend,
        "_adjust_coordinates_for_region",
        lambda x, y, region, monitor: (int(x), int(y))
    )
    assert image_search_backend._locate_image("ignored.png", 0.9, 1, None, 0) == (6, 7)
    maximum["value"] = 0.89
    assert image_search_backend._locate_image("ignored.png", 0.9, 1, None, 0) == (None, None)
    assert image_search_backend._locate_image("ignored.png", 0.9, 2, None, 0) == [(3, 2), (4, 2)]
    assert image_search_backend._locate_image("ignored.png", 0.9, 0, None, 0) == [
        (3, 2), (4, 2), (3, 3), (4, 3)
    ]
    highlighted_rectangles = []
    monkeypatch.setattr(image_search_backend, "_highlight_rectangles", highlighted_rectangles.extend)
    assert image_search_backend._locate_image(
        "ignored.png", 0.9, 2, None, 0, highlight_matches = True
    ) == [(3, 2), (4, 2)]
    assert highlighted_rectangles == [(0, 0, 6, 4), (1, 0, 7, 4)]
    maximum["value"] = 0.95
    assert image_search_backend._locate_image(
        "ignored.png", 0.9, 1, None, 0, highlight_matches = True
    ) == (6, 7)
    assert highlighted_rectangles[-1] == (3, 5, 9, 9)
    monkeypatch.setattr(image_search_backend.cv2, "imdecode", lambda *_: None)
    with pytest.raises(ValueError, match = "Failed to read image"):
        image_search_backend._locate_image("ignored.png", 0.9, 1, None, 0)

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
        assert index == highlight_module._GWL_EXSTYLE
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
    assert elapsed_milliseconds[0] == 2500
    assert root_quit == [True]
    assert root_destroyed == [True]
    assert window_handles == [123]
    assert window_styles == [
        highlight_module._WS_EX_TRANSPARENT
        | highlight_module._WS_EX_TOOLWINDOW
        | highlight_module._WS_EX_LAYERED
        | highlight_module._WS_EX_NOACTIVATE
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
        {"left": -1920, "top": 0, "width": 3840, "height": 1080},
        {"left": -1920, "top": 0, "width": 1920, "height": 1080}
    ])
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    assert image_search_backend._adjust_coordinates_for_region(
        100, 50, region = None, monitor_index = 1
    ) == (-1820, 50)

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