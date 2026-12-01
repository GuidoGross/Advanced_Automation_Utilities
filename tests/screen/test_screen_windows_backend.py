import advanced_automation_utilities.backend.windows.screen._screen as screen_backend
import advanced_automation_utilities.backend.windows.screen._screen_info as screen_info_backend
import advanced_automation_utilities.backend.windows.screen._screen_capture as screen_capture_backend
import advanced_automation_utilities.backend.windows.screen._image_search as image_search_backend
import advanced_automation_utilities.backend.windows.screen._text_recognition as text_recognition_backend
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
    capture = _Capture([
        {"left": -10, "top": 20, "width": 100, "height": 50},
        {"left": 100, "top": 200, "width": 800, "height": 600}
    ])
    calls = []

    def set_work_area(_, __, pointer, ___):
        rectangle = ctypes.cast(pointer, ctypes.POINTER(screen_info_backend.ctypes.wintypes.RECT)).contents
        rectangle.left, rectangle.top, rectangle.right, rectangle.bottom = (1, 2, 30, 40)

    user32 = SimpleNamespace(
        GetDC = lambda window: calls.append(("get_dc", window)) or 88,
        ReleaseDC = lambda window, context: calls.append(("release_dc", window, context)),
        SystemParametersInfoW = set_work_area
    )
    gdi32 = SimpleNamespace(GetPixel = lambda context, x, y: 0x0032140A)
    monkeypatch.setattr(screen_info_backend.mss, "MSS", lambda: capture)
    monkeypatch.setattr(screen_capture_backend.mss, "MSS", lambda: capture)
    monkeypatch.setattr(screen_info_backend, "_user32", user32)
    monkeypatch.setattr(screen_info_backend, "_gdi32", gdi32)
    assert screen_backend._get_screen_resolution() == (800, 600)
    assert screen_backend._get_pixel_color(0, 20) == (10, 20, 50)
    with pytest.raises(ValueError): screen_backend._get_pixel_color(-11, 20)
    with pytest.raises(ValueError): screen_backend._get_pixel_color(0, 70)
    assert screen_backend._get_work_area() == (1, 2, 30, 40)
    assert calls == [("get_dc", 0), ("release_dc", 0, 88)]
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
    monkeypatch.setattr(image_search_backend.cv2, "imdecode", lambda *_: None)
    with pytest.raises(ValueError, match = "Failed to read image"):
        image_search_backend._locate_image("ignored.png", 0.9, 1, None, 0)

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