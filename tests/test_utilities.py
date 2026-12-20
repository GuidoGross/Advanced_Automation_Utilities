from advanced_automation_utilities._utilities import (
    _validate_between_range,
    _validate_positive,
    _validate_region,
    _validate_options,
    _validate_file_exists,
    _validate_key,
    _apply_variation
)
from advanced_automation_utilities.types import KeyName
from advanced_automation_utilities.timing._wait_until import _WaitUntil
from advanced_automation_utilities.sound._play_beep_sound import _PlayBeepSound
from advanced_automation_utilities.window._resize import _Resize
import advanced_automation_utilities.backend.windows.keyboard._keyboard_utilities as keyboard_utilities_backend
from hypothesis import strategies, given
from typing import get_args
import pytest
import math
import re
import os

@given(
    minimum = strategies.floats(allow_nan = False),
    maximum = strategies.floats(allow_nan = False),
    value = strategies.floats(allow_nan = False)
)
def test_validate_between_range_floats(minimum, maximum, value):
    if not (minimum <= value <= maximum):
        with pytest.raises(ValueError): _validate_between_range(minimum, maximum, test_value = value)
    else: _validate_between_range(minimum, maximum, test_value = value)

@given(minimum = strategies.integers(), maximum = strategies.integers(), value = strategies.integers())
def test_validate_between_range_integers(minimum, maximum, value):
    if not (minimum <= value <= maximum):
        with pytest.raises(ValueError): _validate_between_range(minimum, maximum, test_value = value)
    else: _validate_between_range(minimum, maximum, test_value = value)

def test_validate_between_range_ignores_none(): _validate_between_range(0, 10, optional_argument = None)

@pytest.mark.parametrize(
    "minimum, maximum, value, name, expected_message",
    [
        (0, math.inf, -1, "speed", "cannot be negative"),
        (1, math.inf, 0, "clicks", "greater than or equal to 1"),
        (5, math.inf, 1, "some_value", "greater than or equal to"),
        (0, 1, 2, "confidence", "between 0 and 1")
    ]
)
def test_validate_between_range_error_messages(minimum, maximum, value, name, expected_message):
    with pytest.raises(ValueError, match = expected_message):
        _validate_between_range(minimum, maximum, **{name: value})

@given(
    region = strategies.tuples(
        strategies.integers(), strategies.integers(), strategies.integers(), strategies.integers()
    )
)
def test_validate_region(region):
    left, top, right, bottom = region
    if left >= right or top >= bottom:
        with pytest.raises(ValueError): _validate_region(region)
    else: _validate_region(region)

def test_validate_region_accepts_none(): _validate_region(None)

@given(wrong_length = strategies.lists(strategies.integers(), min_size = 0, max_size = 10))
def test_validate_region_rejects_wrong_length(wrong_length):
    if len(wrong_length) == 4: return
    with pytest.raises(ValueError): _validate_region(tuple(wrong_length))

@given(
    valid_options = strategies.lists(
        strategies.text(min_size = 1), min_size = 1, max_size = 5, unique = True
    ),
    value = strategies.text(min_size = 1)
)
def test_validate_options(valid_options, value):
    if value in valid_options: _validate_options(value, valid_options)
    else:
        with pytest.raises(ValueError): _validate_options(value, valid_options)

def test_validate_options_error_names_the_valid_choices():
    with pytest.raises(ValueError, match = r"left.*right.*middle"):
        _validate_options("diagonal", ["left", "right", "middle"], "mouse button")

def test_validate_file_exists_passes_for_a_real_file(tmp_path):
    real_file = tmp_path / "exists.txt"
    real_file.write_text("content")
    _validate_file_exists(str(real_file))

def test_validate_file_exists_rejects_a_missing_file(tmp_path):
    missing_file = tmp_path / "does_not_exist.txt"
    with pytest.raises(FileNotFoundError): _validate_file_exists(str(missing_file))

@given(name = strategies.text(min_size = 1, max_size = 25).filter(lambda string: string.strip()))
def test_validate_file_exists_error_mentions_the_given_name(name):
    with pytest.raises(FileNotFoundError, match = re.escape(name)):
        _validate_file_exists(os.path.join("does", "not", "exist.txt"), name)

def test_apply_variation_returns_original_value_when_variation_is_zero():
    assert _apply_variation(7, 0) == 7

def test_apply_variation_clamps_negative_result_to_zero(monkeypatch):
    monkeypatch.setattr("advanced_automation_utilities._utilities.random.uniform", lambda *_: -1)
    assert _apply_variation(1, 1) == 0

def test_validate_positive_rejects_zero_and_negative_values_and_ignores_none():
    _validate_positive(value = 0.1, other_value = None)
    for value in (0, -1):
        with pytest.raises(ValueError, match = "Value must be greater than 0"):
            _validate_positive(value = value)

def test_validate_key_rejects_unknown_keys():
    _validate_key("a")
    with pytest.raises(KeyError, match = "not valid or supported"): _validate_key("not-a-key")

def test_key_name_lists_every_named_key():
    named_keys = {name for name in keyboard_utilities_backend._VIRTUAL_KEY_CODES if len(name) > 1}
    assert set(get_args(KeyName)) == named_keys

@pytest.mark.parametrize(
    "create_action",
    [
        lambda: _WaitUntil(lambda: True, poll_interval = 0),
        lambda: _PlayBeepSound(440, 0),
        lambda: _Resize("Notepad", 0, 100),
        lambda: _Resize("Notepad", 100, -5)
    ],
    ids = ["poll-interval", "beep-duration", "width", "height"]
)
def test_documented_minimums_are_validated(create_action):
    with pytest.raises(ValueError): create_action()