from advanced_automation_utilities.screen import Screen, _locate_text
from advanced_automation_utilities.screen._take_screenshot import _TakeScreenshot
from advanced_automation_utilities.screen._locate_image import _LocateImage
from advanced_automation_utilities.screen._read_text import _ReadText
import advanced_automation_utilities.screen.screen as screen_module
import advanced_automation_utilities.screen._screen_action as screen_action_module
import advanced_automation_utilities.screen._resolution as resolution_module
import advanced_automation_utilities.screen._width as width_module
import advanced_automation_utilities.screen._height as height_module
import advanced_automation_utilities.screen._pixel_color as pixel_color_module
import advanced_automation_utilities.screen._on_screen as on_screen_module
import advanced_automation_utilities.screen._work_area as work_area_module
import advanced_automation_utilities.screen._take_screenshot as _take_screenshot_module
import advanced_automation_utilities.screen._locate_image as _locate_image_module
import advanced_automation_utilities.screen._read_text as _read_text_module
import advanced_automation_utilities.screen._locate_text as locate_text_module
import advanced_automation_utilities.backend.windows.screen._screen_capture as _screen_capture_backend
from types import SimpleNamespace
from hypothesis import strategies, settings, example, given
import pytest

class FakeScreen:
    def __init__(self):
        self.mock_image_location = None
        self.mock_pixel_color = (255, 255, 255)
        self.virtual_screen = {
            "left": 0,
            "top": 0,
            "width": 1_920,
            "height": 1_080
        }

    def run_ocr_on_region(self, *args, **kwargs):
        class MockResult: lines = []
        return MockResult()

    def locate_image(self, image_path, region, monitor_index, confidence, match_limit, highlight_matches):
        return self.mock_image_location

    def get_pixel_color(self, x, y):
        left, top = self.virtual_screen["left"], self.virtual_screen["top"]
        width, height = self.virtual_screen["width"], self.virtual_screen["height"]
        if not (left <= x <= left + width - 1) or not (top <= y <= top + height - 1):
            raise ValueError("X and Y must be within the bounds of the virtual screen.")
        return self.mock_pixel_color

@pytest.fixture
def fake_screen(monkeypatch):
    screen = FakeScreen()
    monkeypatch.setattr(locate_text_module, "_run_ocr_on_region", screen.run_ocr_on_region)
    monkeypatch.setattr(_screen_capture_backend, "_take_screenshot", lambda *args, **kwargs: None)
    monkeypatch.setattr(_locate_image_module, "_locate_image", screen.locate_image)
    monkeypatch.setattr(pixel_color_module, "_get_pixel_color", screen.get_pixel_color)
    return screen

def test_screen_facade_delegates_to_actions(monkeypatch):
    recorded_calls = []
    for action_attribute, action_name in (
        ("_TakeScreenshot", "screenshot"),
        ("_LocateImage", "image"),
        ("_ReadText", "read"),
        ("_LocateText", "text")
    ):
        monkeypatch.setattr(
            screen_module,
            action_attribute,
            lambda *arguments, action_name = action_name, **keyword_arguments: SimpleNamespace(
                execute = lambda: recorded_calls.append(
                    (action_name, arguments, keyword_arguments)
                ) or action_name
            )
        )
    screen = screen_module.Screen()
    assert screen.take_screenshot() == "screenshot"
    assert screen.locate_image("image.png") == "image"
    assert screen.read_text() == "read"
    assert screen.locate_text("text") == "text"
    recorded_calls_by_name = {name: call for name, *call in recorded_calls}
    assert recorded_calls_by_name["image"][1]["match_limit"] == 1
    assert recorded_calls_by_name["image"][1]["highlight_matches"] is False
    assert recorded_calls_by_name["text"][1]["match_limit"] == 1
    assert recorded_calls_by_name["text"][1]["highlight_matches"] is False

def test_abstract_screen_action_probe():
    class ScreenActionProbe(screen_action_module._ScreenAction):
        def execute(self): return super().execute()

    assert ScreenActionProbe().execute() is None

def test_take_screenshot_accepts_no_save_path(monkeypatch):
    monkeypatch.setattr(
        _take_screenshot_module,
        "_take_screenshot",
        lambda region, monitor_index, save_path: "a-screenshot-object"
    )
    assert _TakeScreenshot().execute() == "a-screenshot-object"

def test_take_screenshot_passes_the_save_path_through(tmp_path, monkeypatch):
    captured_calls = {}
    monkeypatch.setattr(
        _take_screenshot_module,
        "_take_screenshot",
        lambda region, monitor_index, save_path: captured_calls.setdefault("save_path", save_path)
    )
    destination_file_path = str(tmp_path / "screenshot_output.png")
    _TakeScreenshot(save_path = destination_file_path).execute()
    assert captured_calls["save_path"] == destination_file_path

def test_take_screenshot_with_region_delegates_correctly(monkeypatch):
    captured_screenshots = []
    monkeypatch.setattr(
        _take_screenshot_module,
        "_take_screenshot",
        lambda *arguments: captured_screenshots.append(arguments) or "capture"
    )
    assert _take_screenshot_module._TakeScreenshot(region = (0, 0, 1, 1)).execute() == "capture"
    assert captured_screenshots == [((0, 0, 1, 1), 0, None)]

def test_take_screenshot_rejects_a_non_string_save_path():
    with pytest.raises(ValueError): _TakeScreenshot(save_path = 12_345)

def test_locate_image_delegates_with_every_argument(tmp_path, monkeypatch):
    dummy_image_path = tmp_path / "dummy_image.png"
    dummy_image_path.write_bytes(b"\x00")
    captured_calls = {}
    monkeypatch.setattr(
        _locate_image_module,
        "_locate_image",
        lambda *arguments: captured_calls.setdefault("arguments", arguments)
    )
    _LocateImage(
        str(dummy_image_path),
        confidence = 0.8,
        match_limit = 3,
        region = (0, 0, 10, 10),
        monitor_index = 1,
        highlight_matches = True
    ).execute()
    assert captured_calls["arguments"] == (str(dummy_image_path), (0, 0, 10, 10), 1, 0.8, 3, True)
    assert _LocateImage(str(dummy_image_path)).match_limit == 1

def test_locate_image_rejects_a_missing_file(tmp_path):
    missing_path = tmp_path / "does_not_exist.png"
    with pytest.raises(FileNotFoundError): _LocateImage(str(missing_path))

@given(
    confidence = strategies.one_of(
        strategies.floats(max_value = -0.001), strategies.floats(min_value = 1.001)
    )
)
def test_locate_image_rejects_confidence_outside_zero_one(confidence, tmp_path):
    dummy_image_path = tmp_path / "dummy_image.png"
    dummy_image_path.write_bytes(b"\x00")
    with pytest.raises(ValueError): _LocateImage(str(dummy_image_path), confidence = confidence)

@given(match_limit = strategies.integers(max_value = 0))
def test_locate_image_rejects_a_match_limit_below_one(match_limit, tmp_path):
    dummy_image_path = tmp_path / "dummy_image.png"
    dummy_image_path.write_bytes(b"\x00")
    with pytest.raises(ValueError): _LocateImage(str(dummy_image_path), match_limit = match_limit)

def test_read_text_returns_the_ocr_result_text(monkeypatch):
    class FakeOcrResult: text = "hello world"
    monkeypatch.setattr(
        _read_text_module, "_run_ocr_on_region", lambda region, monitor_index: FakeOcrResult()
    )
    assert _ReadText().execute() == "hello world"

def test_read_text_rejects_an_invalid_region():
    with pytest.raises(ValueError): _ReadText(region = (10, 10, 5, 5))

@given(text = strategies.text(min_size = 1))
@settings(deadline = None)
def test_locate_text_handles_all_strings(text, fake_screen):
    if not text.strip():
        with pytest.raises(ValueError): _locate_text._LocateText(text, exact_match = False).execute()
    else:
        coordinates = _locate_text._LocateText(text, exact_match = False, match_limit = None).execute()
        assert coordinates == []

def test_locate_text_matches_a_distinct_word_not_a_substring_of_its_neighbor(monkeypatch):
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda region, monitor_index: SimpleNamespace(
            lines = [_create_mock_line(("Skip", 0, 140), ("on", 200, 40))]
        )
    )
    coordinates = locate_text_module._LocateText("on", exact_match = False).execute()
    assert coordinates == (220, 20)

def test_locate_text_finds_the_center_of_a_multi_word_phrase(monkeypatch):
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda region, monitor_index: SimpleNamespace(
            lines = [_create_mock_line(("Save", 100, 80), ("as", 200, 50))]
        )
    )
    coordinates = locate_text_module._LocateText("Save as", exact_match = False).execute()
    assert coordinates == (175, 20)

def test_locate_text_exact_match_true_positive(monkeypatch):
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda region, monitor_index: SimpleNamespace(lines = [_create_mock_line(("Submit", 0, 80))])
    )
    coordinates = locate_text_module._LocateText("Submit", match_limit = 1, exact_match = True).execute()
    assert coordinates == (40, 20)

def test_locate_text_exact_match_requires_the_whole_line_not_a_substring(monkeypatch):
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda region, monitor_index: SimpleNamespace(
            lines = [_create_mock_line(("Submit", 0, 80), ("form", 90, 70), ("now", 170, 60))]
        )
    )
    coordinates = locate_text_module._LocateText("Submit", exact_match = True).execute()
    assert coordinates == (None, None)
    assert locate_text_module._LocateText(
        "Submit", match_limit = 1, exact_match = True
    ).execute() == (None, None)

def test_locate_text_returns_multiple_matches_up_to_match_limit(monkeypatch):
    def make_matching_line(x_coordinate, y_coordinate):
        bounding_rectangle = _create_mock_bounding_rect(
            x_coordinate, width = 30, y_coordinate = y_coordinate
        )
        return SimpleNamespace(
            text = "target", words = [SimpleNamespace(text = "target", bounding_rect = bounding_rectangle)]
        )

    lines = [make_matching_line(10, 10), make_matching_line(50, 40), make_matching_line(90, 70)]
    monkeypatch.setattr(
        locate_text_module, "_run_ocr_on_region", lambda *args: SimpleNamespace(lines = lines)
    )
    monkeypatch.setattr(
        locate_text_module, "_adjust_coordinates_for_region", lambda x, y, *args: (int(x), int(y))
    )
    highlighted_rectangles = []
    monkeypatch.setattr(locate_text_module, "_highlight_rectangles", highlighted_rectangles.extend)
    all_matches = [(25, 20), (65, 50), (105, 80)]
    assert locate_text_module._LocateText("target").execute() == (25, 20)
    assert locate_text_module._LocateText("target", match_limit = None).execute() == all_matches
    assert locate_text_module._LocateText("target", match_limit = 2).execute() == [(25, 20), (65, 50)]
    assert locate_text_module._LocateText(
        "target", match_limit = 2, highlight_matches = True
    ).execute() == [(25, 20), (65, 50)]
    assert highlighted_rectangles == [(10, 10, 40, 30), (50, 40, 80, 60)]

def test_locate_text_line_and_word_filtering(monkeypatch):
    bounding_box = SimpleNamespace(x = 2, y = 3, width = 4, height = 5)
    unmatched_line = SimpleNamespace(text = "other", words = [])
    candidate_line_without_word_match = SimpleNamespace(
        text = "contains target", words = [SimpleNamespace(text = "other", bounding_rect = bounding_box)]
    )
    matching_line = SimpleNamespace(
        text = "target", words = [SimpleNamespace(text = "target", bounding_rect = bounding_box)]
    )
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda *args: SimpleNamespace(
            lines = [unmatched_line, candidate_line_without_word_match, matching_line]
        )
    )
    monkeypatch.setattr(locate_text_module, "_adjust_coordinates_for_region", lambda x, y, *args: (x, y))
    assert locate_text_module._LocateText("target", match_limit = None).execute() == [(4, 5.5)]
    exact_mismatch_line = SimpleNamespace(text = "almost", words = [])
    exact_match_line = SimpleNamespace(
        text = "Exact", words = [SimpleNamespace(text = "different", bounding_rect = bounding_box)]
    )
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda *args: SimpleNamespace(lines = [exact_mismatch_line, exact_match_line])
    )
    assert locate_text_module._LocateText(
        "Exact", match_limit = None, exact_match = True
    ).execute() == [(4, 5.5)]

def test_locate_text_highlights_all_matches_and_returns_the_first(monkeypatch):
    bounding_rect = _create_mock_bounding_rect(10, width = 30)
    first_line = SimpleNamespace(
        text = "target", words = [SimpleNamespace(text = "target", bounding_rect = bounding_rect)]
    )
    second_line = SimpleNamespace(
        text = "target", words = [
            SimpleNamespace(
                text = "target", bounding_rect = _create_mock_bounding_rect(50, y_coordinate = 40)
            )
        ]
    )
    highlighted_rectangles = []
    monkeypatch.setattr(
        locate_text_module,
        "_run_ocr_on_region",
        lambda *args: SimpleNamespace(lines = [first_line, second_line])
    )
    monkeypatch.setattr(
        locate_text_module, "_adjust_coordinates_for_region", lambda x, y, *args: (int(x), int(y))
    )
    monkeypatch.setattr(locate_text_module, "_highlight_rectangles", highlighted_rectangles.extend)
    coordinates = locate_text_module._LocateText(
        "target", match_limit = None, highlight_matches = True
    ).execute()
    assert coordinates == [(25, 20), (80, 50)]
    assert highlighted_rectangles == [(10, 10, 40, 30), (50, 40, 110, 60)]

def test_locate_text_with_highlighting_returns_none_when_no_match_exists(monkeypatch):
    highlighted_rectangles = []
    monkeypatch.setattr(
        locate_text_module, "_run_ocr_on_region", lambda *args: SimpleNamespace(lines = [])
    )
    monkeypatch.setattr(locate_text_module, "_highlight_rectangles", highlighted_rectangles.extend)
    assert locate_text_module._LocateText(
        "missing", match_limit = None, highlight_matches = True
    ).execute() == []
    assert highlighted_rectangles == []

@given(match_limit = strategies.integers(max_value = 0))
def test_locate_text_rejects_a_match_limit_below_one(match_limit):
    with pytest.raises(ValueError): locate_text_module._LocateText("target", match_limit = match_limit)

@given(text = strategies.just(""))
@example(text = "    ")
def test_locate_text_with_empty_strings(text, fake_screen):
    with pytest.raises(ValueError): _locate_text._LocateText(text, exact_match = False).execute()

def _create_mock_bounding_rect(x_coordinate, width = 60, y_coordinate = 10, height = 20):
    return SimpleNamespace(x = x_coordinate, y = y_coordinate, width = width, height = height)

def _create_mock_word(text, x_coordinate, width = 60):
    return SimpleNamespace(
        text = text, bounding_rect = _create_mock_bounding_rect(x_coordinate, width = width)
    )

def _create_mock_line(*word_definitions):
    normalized_word_definitions = [
        (word_definition[0], word_definition[1], word_definition[2] if len(word_definition) > 2 else 60)
        for word_definition in word_definitions
    ]
    return SimpleNamespace(
        text = " ".join(word_text for word_text, _, _ in normalized_word_definitions),
        words = [
            _create_mock_word(word_text, x_coordinate, width = word_width)
            for word_text, x_coordinate, word_width in normalized_word_definitions
        ]
    )

def test_screen_simple_properties(monkeypatch):
    for module in (resolution_module, width_module, height_module):
        monkeypatch.setattr(module, "_get_screen_resolution", lambda: (1_920, 1_080))
    monkeypatch.setattr(work_area_module, "_get_work_area", lambda: (0, 0, 1_920, 1_040))
    screen = Screen()
    assert screen.resolution == (1_920, 1_080)
    assert screen.width == 1_920
    assert screen.height == 1_080
    assert screen.work_area == (0, 0, 1_920, 1_040)

def test_screen_returns_positive_resolution():
    width, height = Screen().resolution
    assert width > 0 and height > 0

@given(
    red = strategies.integers(0, 255),
    green = strategies.integers(0, 255),
    blue = strategies.integers(0, 255)
)
def test_pixel_color_rgb_and_hexadecimal_agree(red, green, blue, monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (red, green, blue)
    )
    screen = Screen()
    assert screen.pixel_color(0, 0, format = "rgb") == (red, green, blue)
    assert screen.pixel_color(0, 0, format = "hexadecimal") == f"#{red:02x}{green:02x}{blue:02x}"

def test_pixel_color_rejects_a_format_outside_the_declared_literal(monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (0, 0, 0)
    )
    with pytest.raises(ValueError): Screen().pixel_color(0, 0, format = "hex")

def test_pixel_matches_color_uses_default_tolerance(monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (100, 100, 100)
    )
    assert Screen().pixel_matches_color(0, 0, (125, 100, 100)) is True

def test_pixel_matches_color_accepts_an_iterable_of_rgb_colors(monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (127, 127, 127)
    )
    expected_colors = ((0, 0, 0), (255, 255, 255), (127, 127, 127))
    assert Screen().pixel_matches_color(0, 0, (color for color in expected_colors), tolerance = 1) is True

def test_pixel_matches_color_accepts_hexadecimal_strings_and_rejects_integers(monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (18, 52, 86)
    )
    assert Screen().pixel_matches_color(0, 0, "#123456", tolerance = 1) is True
    assert Screen().pixel_matches_color(0, 0, ["#000000", "#123456"], tolerance = 1) is True
    with pytest.raises(TypeError): Screen().pixel_matches_color(0, 0, 0x123456, tolerance = 1)

@pytest.mark.parametrize(
    "expected_color, exception_type",
    [
        ("#FFF", ValueError),
        ("#GGGGGG", ValueError),
        ((0, 1), TypeError),
        ((0, 1, 256), TypeError),
        ([123], TypeError)
    ]
)
def test_pixel_matches_color_rejects_invalid_colors(expected_color, exception_type, monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (0, 0, 0)
    )
    with pytest.raises(exception_type): Screen().pixel_matches_color(0, 0, expected_color)

def test_pixel_matches_color_returns_false_for_an_empty_color_iterable(monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (0, 0, 0)
    )
    assert Screen().pixel_matches_color(0, 0, []) is False

@given(
    actual_color = strategies.tuples(*(strategies.integers(0, 255),) * 3),
    tolerance = strategies.floats(min_value = 0, max_value = 1, allow_nan = False)
)
def test_pixel_matches_color_always_matches_itself(actual_color, tolerance, monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: actual_color
    )
    screen = Screen()
    assert screen.pixel_matches_color(0, 0, actual_color, tolerance = tolerance) is True

@given(actual_color = strategies.tuples(*(strategies.integers(0, 255),) * 3))
def test_pixel_matches_color_rejects_a_far_color_at_strict_tolerance(actual_color, monkeypatch):
    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: actual_color
    )
    screen = Screen()
    far_color = (
        255 if actual_color[0] < 128 else 0,
        255 if actual_color[1] < 128 else 0,
        255 if actual_color[2] < 128 else 0
    )
    assert screen.pixel_matches_color(0, 0, far_color, tolerance = 1) is False

def test_screen_pixel_and_on_screen_methods(monkeypatch):
    class FakeMssCapture:
        def __enter__(self): return self

        def __exit__(self, *args): return False

        monitors = [
            {"left": 0, "top": 0, "width": 50, "height": 50},
            {"left": 100, "top": 200, "width": 50, "height": 50}
        ]

    monkeypatch.setattr(
        pixel_color_module, "_get_pixel_color", lambda x_coordinate, y_coordinate: (10, 20, 30)
    )
    monkeypatch.setattr(on_screen_module, "mss", SimpleNamespace(MSS = FakeMssCapture))
    screen = Screen()
    assert screen.pixel_color(1, 2, "hexadecimal") == "#0a141e"
    assert screen.pixel_matches_color(1, 2, "#0a141e") is True
    assert screen.on_screen(100, 200, monitor_index = 1) is True
    assert screen.on_screen(150, 250, monitor_index = 1) is False
    assert screen.on_screen(10, 20, region = (10, 20, 30, 40), monitor_index = 1) is True
    assert screen.on_screen(30, 20, region = (10, 20, 30, 40), monitor_index = 1) is False
    assert screen.on_screen(110, 220, region = (10, 20, 30, 40), monitor_index = 1) is False

def test_screen_returns_valid_work_area_bounds():
    left, top, right, bottom = Screen().work_area
    assert right > left and bottom > top