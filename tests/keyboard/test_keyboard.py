from advanced_automation_utilities.keyboard import KeyboardPhysics, _write
from advanced_automation_utilities.keyboard._block_key import _BlockKey
from advanced_automation_utilities.keyboard._unblock_key import _UnblockKey
from advanced_automation_utilities.keyboard._hold_key import _HoldKey
from advanced_automation_utilities.keyboard._release_key import _ReleaseKey
from advanced_automation_utilities.keyboard._press_key import _PressKey
from advanced_automation_utilities.keyboard._hotkey import _Hotkey
from advanced_automation_utilities.backend.windows.keyboard._keyboard_map import (
    _KeyboardMap, _PhysicalKey
)
from advanced_automation_utilities.presets import KEYBOARD_SLOW, KEYBOARD_NORMAL, KEYBOARD_FAST
import advanced_automation_utilities.keyboard.keyboard as keyboard_module
import advanced_automation_utilities.keyboard._keyboard_action as keyboard_action_module
import advanced_automation_utilities.keyboard._is_pressed as is_pressed_module
import advanced_automation_utilities.keyboard._block_key as block_key_module
import advanced_automation_utilities.keyboard._unblock_key as unblock_key_module
import advanced_automation_utilities.keyboard._hold_key as hold_key_module
import advanced_automation_utilities.keyboard._release_key as release_key_module
import advanced_automation_utilities.keyboard._press_key as press_key_module
import advanced_automation_utilities.keyboard._hotkey as hotkey_module
import advanced_automation_utilities.keyboard._write as write_module
import advanced_automation_utilities.backend.windows.keyboard._key_repeat as key_repeat_module
from types import SimpleNamespace
from dataclasses import FrozenInstanceError
from hypothesis import strategies, settings, example, given
import pytest
import threading

class FakeKeyboard:
    def __init__(self):
        self.text = ""
        self.cursor = 0

    def send_unicode(self, string):
        self.text = self.text[:self.cursor] + string + self.text[self.cursor:]
        self.cursor += len(string)

@pytest.fixture
def fake_keyboard(monkeypatch):
    keyboard = FakeKeyboard()
    monkeypatch.setattr(write_module, "_send_unicode_key_down", lambda text: None)
    monkeypatch.setattr(write_module, "_send_unicode_key_up", keyboard.send_unicode)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: None)
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _layout: None)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)

    def mock_execute(self):
        match self.key:
            case "backspace":
                if keyboard.cursor > 0:
                    keyboard.text = keyboard.text[:keyboard.cursor - 1] + keyboard.text[keyboard.cursor:]
                    keyboard.cursor -= 1
            case "left_arrow":
                if keyboard.cursor > 0: keyboard.cursor -= 1
            case "right_arrow":
                if keyboard.cursor < len(keyboard.text): keyboard.cursor += 1
            case _: pass

    monkeypatch.setattr(_PressKey, "execute", mock_execute)
    return keyboard

def test_keyboard_facade_and_key_state_query(monkeypatch):
    recorded_calls = []
    for action_attribute, action_name in (
        ("_BlockKey", "block"), ("_UnblockKey", "unblock"), ("_HoldKey", "hold"),
        ("_ReleaseKey", "release"), ("_PressKey", "press"), ("_Hotkey", "hotkey"),
        ("_Write", "write")
    ):
        monkeypatch.setattr(
            keyboard_module,
            action_attribute,
            lambda *arguments, action_name = action_name, **keyword_arguments: SimpleNamespace(
                execute = lambda: recorded_calls.append(
                    (action_name, arguments, keyword_arguments)
                ) or action_name
            )
        )
    keyboard = keyboard_module.Keyboard()
    assert keyboard.block_key("a") is keyboard
    assert keyboard.unblock_key("a") is keyboard
    assert keyboard.hold_key("a") is keyboard
    assert keyboard.release_key("a") is keyboard
    assert keyboard.press_key("a") is keyboard
    assert keyboard.hotkey("ctrl", "a") is keyboard
    assert keyboard.write("hello") is keyboard
    assert recorded_calls[-1][2]["use_unicode"] is False
    assert keyboard.write("hello", use_unicode = True) is keyboard
    assert recorded_calls[-1][2]["use_unicode"] is True
    assert [name for name, _, _ in recorded_calls] == [
        "block", "unblock", "hold", "release", "press", "hotkey", "write", "write"
    ]
    monkeypatch.setattr(is_pressed_module, "_get_virtual_key_code", lambda key: key == "a")
    monkeypatch.setattr(is_pressed_module, "_read_pressed_state", lambda key: key == "a")
    assert keyboard_module.Keyboard().is_pressed("a") is True
    with pytest.raises(KeyError): keyboard_module.Keyboard().is_pressed("unsupported")

def test_abstract_keyboard_action_probe():
    class KeyboardActionProbe(keyboard_action_module._KeyboardAction):
        def execute(self): return super().execute()

    supplied_physics = KeyboardPhysics()
    assert KeyboardActionProbe().physics is not None
    assert KeyboardActionProbe(supplied_physics).physics is supplied_physics
    assert KeyboardActionProbe().execute() is None

def test_keyboard_physics_is_immutable():
    physics = KeyboardPhysics(typing_error_chance = 0.05)
    with pytest.raises(FrozenInstanceError): setattr(physics, "typing_error_chance", 1)

@pytest.mark.parametrize("field_name", ("typing_modifier_error_chance", "typing_caps_lock_error_chance"))
def test_keyboard_physics_rejects_out_of_range_typing_error_probabilities(field_name):
    with pytest.raises(ValueError): KeyboardPhysics(**{field_name: -0.1})
    with pytest.raises(ValueError): KeyboardPhysics(**{field_name: 1.1})

@pytest.mark.parametrize(
    "field_name", ("typing_key_overlap_duration", "typing_key_overlap_duration_variation")
)
def test_keyboard_physics_rejects_negative_key_overlap_durations(field_name):
    with pytest.raises(ValueError): KeyboardPhysics(**{field_name: -0.1})

def test_keyboard_physics_rejects_out_of_range_key_overlap_chance():
    with pytest.raises(ValueError): KeyboardPhysics(typing_key_overlap_chance = -0.1)
    with pytest.raises(ValueError): KeyboardPhysics(typing_key_overlap_chance = 1.1)

def test_keyboard_physics_rejects_incompatible_key_overlap_timing():
    with pytest.raises(ValueError):
        KeyboardPhysics(
            press_delay = 0.02,
            press_delay_variation = 0.5,
            press_duration = 0.1,
            press_duration_variation = 0.2,
            typing_key_overlap_chance = 0.5,
            typing_key_overlap_duration = 0.05,
            typing_key_overlap_duration_variation = 0.5
        )

def test_write_overlaps_distinct_physical_keys_by_the_configured_duration(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02
    )
    write_module._Write("ab", physics = physics).execute()
    assert [event for event in events if event[0] in ("down", "up")] == [
        ("down", (ord("a"), 0)), ("down", (ord("b"), 0)), ("up", (ord("a"), 0)), ("up", (ord("b"), 0))
    ]
    assert [event[1] for event in events if event[0] == "wait" and event[1] > 0] == pytest.approx(
        [0.03, 0.02, 0.03]
    )

def test_write_does_not_overlap_consecutive_presses_of_the_same_physical_key(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda _character: (65, 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02
    )
    write_module._Write("ab", physics = physics).execute()
    first_release_index = events.index(("up", (65, 0)))
    second_press_index = events.index(("down", (65, 0)), first_release_index + 1)
    assert first_release_index < second_press_index

def test_write_does_not_overlap_transitions_with_modifiers(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self): events.append(("modified", self.key))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(
        write_module, "_get_character_action", lambda character: (65, 1) if character == "A" else (65, 0)
    )
    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02,
        hotkey_delay = 0
    )
    write_module._Write("aA", physics = physics).execute()
    release_index = events.index(("up", (65, 0)))
    modified_press_index = events.index(("modified", (65, 1)))
    assert release_index < modified_press_index

def test_write_unicode_fallback_breaks_key_overlapping(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(
        write_module,
        "_get_character_action",
        lambda character: (ord(character), 0) if character != "Ω" else None
    )
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("key_up" if key_released else "key_down", key))
    )
    monkeypatch.setattr(
        write_module,
        "_send_unicode_key_down",
        lambda character: events.append(("unicode_down", character))
    )
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda character: events.append(("unicode_up", character))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02
    )
    write_module._Write("aΩb", physics = physics).execute()
    first_key_release = events.index(("key_up", (ord("a"), 0)))
    unicode_press = events.index(("unicode_down", "Ω"))
    unicode_release = events.index(("unicode_up", "Ω"))
    second_key_press = events.index(("key_down", (ord("b"), 0)))
    assert first_key_release < unicode_press < unicode_release < second_key_press

def test_write_releases_overlapping_keys_if_typing_raises(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, _duration): pass

    def fail_after_key_down(self, _character, timing, **_keyword_arguments):
        self._press_key("a", timing, self._physical_key_physics)
        raise RuntimeError("typing failed")

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module._Write, "_type_character", fail_after_key_down)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.01
    )
    with pytest.raises(RuntimeError, match = "typing failed"):
        write_module._Write("a", physics = physics).execute()
    assert events == [("down", "a"), ("up", "a")]

def test_write_can_overlap_distinct_correction_and_navigation_keys(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0.05,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02
    )
    writer = write_module._Write("a", physics = physics)
    timing = FakeTiming()
    writer._correct_with_arrows("a", 1, timing, physics, physics)
    left_arrow_release = events.index(("up", "left_arrow"))
    backspace_press = events.index(("down", "backspace"))
    assert backspace_press < left_arrow_release
    writer._wait_for_key_releases(timing)

@pytest.mark.parametrize("scenario", ["disallowed", "modified", "auto-repeat"])
def test_write_press_key_falls_back_when_overlap_is_not_applicable(monkeypatch, scenario):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self): events.append(("press", self.key))

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(
        write_module, "_get_virtual_key_code", lambda key: (ord(key), 1 if scenario == "modified" else 0)
    )
    press_duration = 0.6 if scenario == "auto-repeat" else 0.05
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = press_duration,
        typing_key_overlap_chance = 0.5,
        typing_key_overlap_duration = 0.01
    )
    writer = write_module._Write("", physics = physics)
    writer._press_key("a", FakeTiming(), physics, allow_overlap = scenario != "disallowed")
    assert events == [("press", "a")]

def test_write_press_key_falls_back_when_key_has_no_virtual_key_code(monkeypatch):
    pressed_keys = []

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self): pressed_keys.append(self.key)

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda _key: None)
    physics = KeyboardPhysics(
        press_delay = 0.01, typing_key_overlap_chance = 0.5, typing_key_overlap_duration = 0.01
    )
    writer = write_module._Write("", physics = physics)
    writer._press_key("unsupported", None, physics)
    assert pressed_keys == ["unsupported"]

def test_write_ignores_an_overlap_plan_for_a_different_key(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda key: (ord(key), 0))
    monkeypatch.setattr(write_module.random, "random", lambda: 1)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_key_overlap_chance = 0.5,
        typing_key_overlap_duration = 0.02
    )
    writer = write_module._Write("", physics = physics)
    previous_key_press = {"key": "a", "virtual_key": ord("a"), "release_time": 0.1}
    writer._active_key_presses.append(previous_key_press)
    writer._last_key_press = previous_key_press
    writer._planned_key_press = {"virtual_key": ord("x"), "overlap": True}
    writer._press_key("b", FakeTiming(), physics)
    assert writer._planned_key_press is None
    assert events.index(("up", "a")) < events.index(("down", "b"))

def test_write_falls_back_when_overlap_start_time_has_passed(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda key: (ord(key), 0))
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.1,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.05
    )
    writer = write_module._Write("", physics = physics)
    previous_key_press = {"key": "a", "virtual_key": ord("a"), "release_time": 0.05}
    writer._active_key_presses.append(previous_key_press)
    writer._last_key_press = previous_key_press
    writer._write_elapsed = 0.04
    writer._press_key("b", FakeTiming(), physics)
    assert events.index(("up", "a")) < events.index(("down", "b"))
    assert events[0][0] == "wait"
    assert events[0][1] == pytest.approx(0.01)

def test_write_skips_overlap_when_random_chance_does_not_match(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 1)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_key_overlap_chance = 0.5,
        typing_key_overlap_duration = 0.02
    )
    write_module._Write("ab", physics = physics).execute()
    assert events.index(("up", (ord("a"), 0))) < events.index(("down", (ord("b"), 0)))

@pytest.mark.parametrize(
    "overlap_chance, random_values, expected_overlaps",
    [(0.25, [0, 1, 1, 1] * 5, 5), (0.5, [0, 1] * 10, 10)]
)
def test_write_applies_overlap_probability_to_eligible_transitions(
    monkeypatch, overlap_chance, random_values, expected_overlaps
):
    events = []
    random_values = iter(random_values)

    class FakeTiming:
        def __init__(self): self.now = 0

        def wait(self, duration):
            events.append(("wait", self.now, duration))
            self.now += duration

    timing = FakeTiming()
    monkeypatch.setattr(write_module, "Timing", lambda: timing)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(
            ("up" if key_released else "down", timing.now, key)
        )
    )
    monkeypatch.setattr(write_module.random, "random", lambda: next(random_values))
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_key_overlap_chance = overlap_chance,
        typing_key_overlap_duration = 0.02,
        typing_error_chance = 0,
        typing_modifier_error_chance = 0
    )
    write_module._Write("ab" * 10 + "a", physics = physics).execute()
    key_presses = []
    active_key_presses = {}
    for event_type, event_time, key in events:
        match event_type:
            case "down":
                key_press = {"key": key, "press_time": event_time}
                active_key_presses[key] = key_press
                key_presses.append(key_press)
            case "up": active_key_presses.pop(key)["release_time"] = event_time
    overlap_durations = [
        previous["release_time"] - current["press_time"]
        for previous, current in zip(key_presses, key_presses[1:])
        if previous["release_time"] > current["press_time"]
    ]
    assert len(overlap_durations) == expected_overlaps
    assert overlap_durations == pytest.approx([0.02] * expected_overlaps)

def test_write_applies_variations_to_overlapping_key_timing(monkeypatch):
    events = []
    variations = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)

    def apply_variation(value, variation):
        variations.append((value, variation))
        return value

    monkeypatch.setattr(write_module, "_apply_variation", apply_variation)
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda key: (ord(key), 0))
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_delay_variation = 0.5,
        press_duration = 0.1,
        press_duration_variation = 0.2,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02,
        typing_key_overlap_duration_variation = 0.5
    )
    writer = write_module._Write("", physics = physics)
    timing = FakeTiming()
    writer._press_key("a", timing, physics)
    writer._press_key("b", timing, physics)
    writer._wait_for_key_releases(timing)
    assert {(value, variation) for value, variation in variations} == {
        (0.01, 0.5), (0.1, 0.2), (0.02, 0.5)
    }

def test_write_wait_press_delay_handles_the_same_next_key_and_variation(monkeypatch):
    waits = []

    class FakeTiming:
        def wait(self, duration): waits.append(duration)

    monkeypatch.setattr(write_module, "_get_character_action", lambda _character: (65, 0))
    monkeypatch.setattr(write_module, "_apply_variation", lambda _value, _variation: 0.015)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_delay_variation = 0.5,
        press_duration = 0.1,
        typing_key_overlap_chance = 0.5,
        typing_key_overlap_duration = 0.02
    )
    writer = write_module._Write("", physics = physics)
    previous_key_press = {"key": "a", "virtual_key": 65, "release_time": 0.1}
    writer._active_key_presses.append(previous_key_press)
    writer._last_key_press = previous_key_press
    writer._wait_press_delay(FakeTiming(), next_character = "a", has_next_character = True)
    assert writer._planned_key_press == {"virtual_key": 65, "overlap": False}
    assert waits == [0.015]

def test_write_wait_press_delay_falls_back_for_an_elapsed_overlap_target(monkeypatch):
    waits = []

    class FakeTiming:
        def wait(self, duration): waits.append(duration)

    monkeypatch.setattr(write_module, "_get_character_action", lambda _character: (66, 0))
    monkeypatch.setattr(write_module, "_apply_variation", lambda _value, _variation: 0.11)
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.1,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02,
        typing_key_overlap_duration_variation = 0.5
    )
    writer = write_module._Write("", physics = physics)
    previous_key_press = {"key": "a", "virtual_key": 65, "release_time": 0.1}
    writer._active_key_presses.append(previous_key_press)
    writer._last_key_press = previous_key_press
    writer._wait_press_delay(FakeTiming(), next_character = "b", has_next_character = True)
    assert writer._planned_key_press == {"virtual_key": 66, "overlap": False}
    assert waits == [0.01]

def test_write_discards_a_planned_press_for_an_ineligible_character(monkeypatch):
    monkeypatch.setattr(write_module, "_get_character_action", lambda _character: (66, 0))
    writer = write_module._Write("")
    writer._planned_key_press = {"virtual_key": 65, "overlap": True, "start_time": 0.1}
    writer._discard_planned_key_press_if_ineligible("b")
    assert writer._planned_key_press is None

def test_write_schedules_overlap_before_intercharacter_wait(monkeypatch):
    events = []

    class FakeTiming:
        def __init__(self): self.now = 0

        def wait(self, duration):
            events.append(("wait", self.now, duration))
            self.now += duration

    timing = FakeTiming()
    monkeypatch.setattr(write_module, "Timing", lambda: timing)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: (ord(character), 0))
    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(
            ("up" if key_released else "down", timing.now, key)
        )
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0)
    physics = KeyboardPhysics(
        press_delay = 0.01,
        press_duration = 0.05,
        typing_special_character_delay = 0.1,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.04
    )
    write_module._Write("!a", physics = physics).execute()
    first_press = next(event for event in events if event[0] == "down")
    second_press = next(event for event in events if event[0] == "down" and event[2] == (ord("a"), 0))
    first_release = next(event for event in events if event[0] == "up" and event[2] == (ord("!"), 0))
    assert second_press[1] < first_release[1]
    assert first_release[1] - second_press[1] == pytest.approx(0.04)
    assert second_press[1] - first_press[1] == pytest.approx(0.01)

def test_write_waits_for_remaining_active_keys_when_last_press_is_stale(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda key: (ord(key[0]), 0))
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0.05,
        typing_key_overlap_chance = 0.5,
        typing_key_overlap_duration = 0.01
    )
    writer = write_module._Write("", physics = physics)
    active_key_press = {"key": "first", "virtual_key": 1, "release_time": 0.1}
    writer._active_key_presses.append(active_key_press)
    writer._last_key_press = {"key": "released", "virtual_key": 2, "release_time": 0}
    writer._press_key("next", FakeTiming(), physics)
    writer._release_active_key_presses()
    assert [event[1] for event in events if event[0] == "wait"] == pytest.approx([0.1])
    assert events.index(("up", "first")) < events.index(("down", "next"))

def test_write_waits_without_advancing_when_a_due_key_has_zero_remaining_time(monkeypatch):
    events = []
    release_calls = 0

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(
        write_module,
        "_send_key",
        lambda key, key_released = False: events.append(("up" if key_released else "down", key))
    )
    physics = KeyboardPhysics()
    writer = write_module._Write("", physics = physics)
    due_key_press = {"key": "due", "virtual_key": 1, "release_time": 0}
    writer._active_key_presses.append(due_key_press)
    writer._last_key_press = due_key_press
    release_due_key_presses = writer._release_due_key_presses

    def delay_first_release():
        nonlocal release_calls
        release_calls += 1
        if release_calls > 1: release_due_key_presses()

    monkeypatch.setattr(writer, "_release_due_key_presses", delay_first_release)
    writer._wait_and_release_due_keys(FakeTiming(), 0)
    assert release_calls > 1
    assert events == [("up", "due")]

def test_write_stops_before_typing_when_cancelled(fake_keyboard):
    stop_event = threading.Event()
    stop_event.set()
    write_module._Write("text", use_unicode = True).execute(stop_event = stop_event)
    assert fake_keyboard.text == ""

def test_write_releases_active_keys_at_a_pause_checkpoint(monkeypatch):
    calls = []

    class PausedTask:
        is_paused = True

        def _is_stop_requested(self, stop_event = None): return False

        def _checkpoint(self, stop_event = None): return True

    writer = write_module._Write("")
    key_press = {"key": "a", "virtual_key": 65, "release_time": 1}
    writer._active_key_presses.append(key_press)
    writer._last_key_press = key_press
    writer._planned_key_press = {"virtual_key": 66}
    monkeypatch.setattr(
        write_module, "_send_key", lambda key, key_released = False: calls.append((key, key_released))
    )
    assert writer._wait_if_paused_or_stopped(PausedTask()) is True
    assert writer._planned_key_press is None
    assert writer._active_key_presses == []
    assert calls == [("a", True)]

def test_write_wait_for_active_interval_completes_with_a_task():
    class ReadyTask:
        is_paused = False

        def _wait_with_pause(self, duration, return_on_pause = False):
            assert duration == 0.1
            assert return_on_pause is True
            return True

    writer = write_module._Write("")
    assert writer._wait_for_active_interval(write_module.Timing(), 0.1, ReadyTask()) is True

def test_write_aborts_release_wait_when_paused_task_cannot_resume(monkeypatch):
    calls = []

    class PausedTask:
        is_paused = True

        def _checkpoint(self, stop_event = None): return False

    task = PausedTask()
    monkeypatch.setattr(write_module, "_ACTIVE_TASK", SimpleNamespace(get = lambda: task))
    monkeypatch.setattr(
        write_module, "_send_key", lambda key, key_released = False: calls.append((key, key_released))
    )
    writer = write_module._Write("")
    writer._active_key_presses.append({"key": "a", "virtual_key": 65, "release_time": 1})
    writer._planned_key_press = {"virtual_key": 66}
    writer._wait_and_release_due_keys(SimpleNamespace(wait = lambda duration: None), 0.1)
    assert writer._planned_key_press is None
    assert writer._active_key_presses == []
    assert calls == [("a", True)]

def test_write_continues_release_wait_after_a_successful_pause_checkpoint(monkeypatch):
    calls = []
    task = SimpleNamespace(is_paused = True, _checkpoint = lambda *_: True)
    monkeypatch.setattr(write_module, "_ACTIVE_TASK", SimpleNamespace(get = lambda: task))
    monkeypatch.setattr(
        write_module, "_send_key", lambda key, key_released = False: calls.append((key, key_released))
    )
    writer = write_module._Write("")
    writer._active_key_presses.append({"key": "a", "virtual_key": 65, "release_time": 1})
    monkeypatch.setattr(writer, "_should_stop", lambda: False)
    waits = []
    writer._wait_and_release_due_keys(
        SimpleNamespace(wait = lambda duration: waits.append(duration)), 0.1
    )
    assert calls == [("a", True)]
    assert waits == [0.1]
    assert writer._write_elapsed == 0.1

def test_write_stops_while_waiting_for_active_keys(monkeypatch):
    writer = write_module._Write("")
    key_press = {"key": "a", "virtual_key": 65, "release_time": 1}
    writer._active_key_presses.append(key_press)
    stop_checks = iter((False, True))
    monkeypatch.setattr(writer, "_should_stop", lambda: next(stop_checks))
    writer._wait_and_release_due_keys(SimpleNamespace(wait = lambda duration: None), 0.1)
    assert writer._active_key_presses == [key_press]
    assert writer._write_elapsed == 0

def test_write_stops_when_an_active_key_interval_is_interrupted(monkeypatch):
    class InterruptedTask:
        is_paused = False

        def _wait_with_pause(self, duration, return_on_pause = False): return False

    task = InterruptedTask()
    monkeypatch.setattr(write_module, "_ACTIVE_TASK", SimpleNamespace(get = lambda: task))
    writer = write_module._Write("")
    key_press = {"key": "a", "virtual_key": 65, "release_time": 1}
    writer._active_key_presses.append(key_press)
    monkeypatch.setattr(writer, "_should_stop", lambda: False)
    writer._wait_and_release_due_keys(write_module.Timing(), 2)
    assert writer._active_key_presses == [key_press]
    assert writer._write_elapsed == 0

def test_write_continues_waiting_after_active_keys_are_released(monkeypatch):
    intervals = []
    writer = write_module._Write("")
    writer._active_key_presses.append({"key": "a", "virtual_key": 65, "release_time": 1})
    monkeypatch.setattr(writer, "_should_stop", lambda: False)

    def wait_for_interval(timing, duration, task):
        intervals.append(duration)
        writer._active_key_presses.clear()
        return True

    monkeypatch.setattr(writer, "_wait_for_active_interval", wait_for_interval)
    writer._wait_and_release_due_keys(SimpleNamespace(wait = lambda duration: None), 2)
    assert intervals == [1, 2]
    assert writer._write_elapsed == 2

def test_write_does_not_press_a_key_after_cancellation(monkeypatch):
    sent_keys = []
    writer = write_module._Write("")
    monkeypatch.setattr(writer, "_should_stop", lambda: True)
    monkeypatch.setattr(
        write_module, "_send_key", lambda key, key_released = False: sent_keys.append(key)
    )
    writer._press_key("a", SimpleNamespace(wait = lambda duration: None), writer.physics)
    assert sent_keys == []

def test_write_stops_before_pressing_a_key_after_its_delay(monkeypatch):
    sent_keys = []
    checks = iter((False, True))
    writer = write_module._Write(
        "",
        physics = KeyboardPhysics(
            press_delay = 0, typing_key_overlap_chance = 1, typing_key_overlap_duration = 0.01
        )
    )
    monkeypatch.setattr(writer, "_should_stop", lambda: next(checks))
    monkeypatch.setattr(writer, "_wait_and_release_due_keys", lambda *args: None)
    monkeypatch.setattr(write_module, "_get_virtual_key_code", lambda key: (65, 0))
    monkeypatch.setattr(
        write_module, "_send_key", lambda key, key_released = False: sent_keys.append(key)
    )
    writer._press_key("a", SimpleNamespace(wait = lambda duration: None), writer.physics)
    assert sent_keys == []

def test_write_stops_typing_extra_characters_when_cancelled(monkeypatch):
    writer = write_module._Write("ab")
    monkeypatch.setattr(writer, "_should_stop", lambda: True)
    assert writer._type_extra_characters(0, SimpleNamespace()) == 0

def test_write_stops_caps_lock_error_simulation_when_cancelled(monkeypatch):
    writer = write_module._Write("a")
    monkeypatch.setattr(writer, "_should_stop", lambda: True)
    monkeypatch.setattr(writer, "_press_key", lambda *args, **kwargs: None)
    monkeypatch.setattr(writer, "_correct_with_backspace", lambda *args: None)
    assert writer._simulate_caps_lock_error(0, SimpleNamespace(), writer.physics, writer.physics) == 0

def test_block_key_sends_the_key_to_the_backend(monkeypatch):
    blocked = []
    monkeypatch.setattr(block_key_module, "_block_key", lambda key: blocked.append(key))
    _BlockKey("a").execute()
    assert blocked == ["a"]

def test_block_key_rejects_an_invalid_key():
    with pytest.raises(KeyError): _BlockKey("not_a_real_key")

def test_unblock_key_sends_the_key_to_the_backend(monkeypatch):
    unblocked = []
    monkeypatch.setattr(unblock_key_module, "_unblock_key", lambda key: unblocked.append(key))
    _UnblockKey("a").execute()
    assert unblocked == ["a"]

def test_unblock_key_rejects_an_invalid_key():
    with pytest.raises(KeyError): _UnblockKey("not_a_real_key")

def test_hold_key_does_not_wait_for_press_duration(monkeypatch):
    sent = []
    waits = []
    monkeypatch.setattr(hold_key_module, "_send_key", lambda key, key_released = False: sent.append(key))
    monkeypatch.setattr(hold_key_module.Timing, "wait", lambda self, duration: waits.append(duration))
    physics = KeyboardPhysics(
        auto_repeat = False, press_delay = 0.1, press_delay_variation = 0, press_duration = 1.5
    )
    _HoldKey("a", physics = physics).execute()
    assert waits == [0.1]
    assert sent == ["a"]

def test_hold_key_repeats_until_the_key_is_released(monkeypatch):
    sent = []
    repeated_key = threading.Event()

    def send_key(key, key_released = False):
        sent.append((key, key_released))
        if len(sent) > 1: repeated_key.set()

    monkeypatch.setattr(hold_key_module, "_send_key", send_key)
    monkeypatch.setattr(release_key_module, "_send_key", send_key)
    monkeypatch.setattr(hold_key_module.Timing, "wait", lambda self, duration: None)
    monkeypatch.setattr(release_key_module.Timing, "wait", lambda self, duration: None)
    monkeypatch.setattr(key_repeat_module, "_send_key", send_key)
    monkeypatch.setattr(key_repeat_module, "_get_virtual_key_code", lambda _: (65, 0))
    monkeypatch.setattr(key_repeat_module, "_REPEAT_DELAY", 0.01)
    monkeypatch.setattr(key_repeat_module, "_REPEAT_INTERVAL", 0.005)
    monkeypatch.setattr(hold_key_module, "_get_virtual_key_code", lambda _: (65, 0))
    try:
        _HoldKey("a", physics = KeyboardPhysics(press_delay = 0)).execute()
        assert repeated_key.wait(timeout = 1)
        _ReleaseKey("a", physics = KeyboardPhysics(press_delay = 0)).execute()
        assert sent[0] == ("a", False)
        assert all(not key_released for _, key_released in sent[:-1])
        assert sent[-1] == ("a", True)
    finally: key_repeat_module._stop_key_repeat("a")

def test_key_repeat_skips_invalid_and_non_repeating_keys(monkeypatch):
    monkeypatch.setattr(key_repeat_module, "_get_virtual_key_code", lambda key: {
        "invalid": None, "shift": (0x10, 0)
    }[key])
    key_repeat_module._start_key_repeat("invalid")
    key_repeat_module._start_key_repeat("shift")
    assert key_repeat_module._active_key_repeats == {}

def test_key_repeat_stops_before_it_starts_and_when_its_state_is_removed():
    class StoppedEvent:
        def wait(self, _duration): return True

    class RunningEvent:
        def wait(self, _duration): return False

    state = {"stop_event": StoppedEvent(), "error": None}
    key_repeat_module._repeat_key("a", (65, 0), state)
    state["stop_event"] = RunningEvent()
    key_repeat_module._active_key_repeats[(65, 0)] = object()
    try: key_repeat_module._repeat_key("a", (65, 0), state)
    finally: key_repeat_module._active_key_repeats.pop((65, 0))

def test_key_repeat_does_not_replace_an_existing_repeat(monkeypatch):
    monkeypatch.setattr(key_repeat_module, "_get_virtual_key_code", lambda _: (65, 0))
    existing_state = object()
    key_repeat_module._active_key_repeats[(65, 0)] = existing_state
    try:
        key_repeat_module._start_key_repeat("a")
        assert key_repeat_module._active_key_repeats[(65, 0)] is existing_state
    finally: key_repeat_module._active_key_repeats.pop((65, 0))

def test_key_repeat_records_send_errors_for_release_to_raise(monkeypatch):
    class RunningEvent:
        def __init__(self): self.is_set = False

        def wait(self, _duration): return False

        def set(self): self.is_set = True

    def fail_to_send_key(*_arguments, **_keyword_arguments): raise OSError("send failed")

    monkeypatch.setattr(key_repeat_module, "_get_virtual_key_code", lambda _: (65, 0))
    state = {
        "stop_event": RunningEvent(), "error": None, "thread": SimpleNamespace(join = lambda: None)
    }
    monkeypatch.setattr(key_repeat_module, "_send_key", fail_to_send_key)
    key_repeat_module._active_key_repeats[(65, 0)] = state
    key_repeat_module._repeat_key("a", (65, 0), state)
    assert isinstance(state["error"], OSError)
    assert state["stop_event"].is_set is True
    assert key_repeat_module._stop_key_repeat("a") is state["error"]

def test_stopping_an_inactive_or_invalid_key_repeat_is_safe(monkeypatch):
    monkeypatch.setattr(
        key_repeat_module, "_get_virtual_key_code", lambda key: None if key == "invalid" else (65, 0)
    )
    assert key_repeat_module._stop_key_repeat("invalid") is None
    assert key_repeat_module._stop_key_repeat("a") is None

def test_hold_key_applies_only_press_delay_variation(monkeypatch):
    class FakeTiming:
        waits = []

        def wait(self, duration): self.waits.append(duration)

    monkeypatch.setattr(hold_key_module, "_get_virtual_key_code", lambda _: (65, 0))
    monkeypatch.setattr(hold_key_module, "Timing", FakeTiming)
    monkeypatch.setattr(hold_key_module, "_send_key", lambda *arguments, **keyword_arguments: None)
    monkeypatch.setattr(hold_key_module, "_apply_variation", lambda *_: 0)
    hold_key_module._HoldKey(
        "a",
        KeyboardPhysics(
            press_delay = 1,
            press_delay_variation = 1,
            press_duration = 1,
            press_duration_variation = 1,
            auto_repeat = False
        )
    ).execute()
    assert FakeTiming.waits == [0]
    monkeypatch.setattr(hold_key_module, "_get_virtual_key_code", lambda _: None)
    with pytest.raises(KeyError): hold_key_module._HoldKey("bad")

@given(press_delay_variation = strategies.floats(min_value = 0, max_value = 0.5, allow_nan = False))
@settings(deadline = None)
def test_release_key_sends_the_release_with_or_without_delay_variation(
    press_delay_variation, monkeypatch
):
    sent = []
    monkeypatch.setattr(
        release_key_module, "_send_key", lambda key, key_released = False: sent.append(key_released)
    )
    monkeypatch.setattr(release_key_module.Timing, "wait", lambda self, duration: None)
    physics = KeyboardPhysics(press_delay = 0.01, press_delay_variation = press_delay_variation)
    _ReleaseKey("a", physics = physics).execute()
    assert sent == [True]

def test_release_key_rejects_an_invalid_key():
    with pytest.raises(KeyError): _ReleaseKey("not_a_real_key")

def test_press_key_holds_then_releases_normally(monkeypatch):
    calls = []
    monkeypatch.setattr(hold_key_module._HoldKey, "execute", lambda self: calls.append("HOLD"))
    monkeypatch.setattr(
        press_key_module.Timing, "wait", lambda self, duration: calls.append(("WAIT", duration))
    )
    monkeypatch.setattr(
        press_key_module,
        "_ReleaseKey",
        lambda key, physics: SimpleNamespace(execute = lambda: calls.append("RELEASE"))
    )
    _PressKey("a", physics = KeyboardPhysics(press_duration = 0.2)).execute()
    assert calls == ["HOLD", ("WAIT", 0.2), "RELEASE"]

def test_press_key_applies_press_duration_variation(monkeypatch):
    durations = []
    monkeypatch.setattr(hold_key_module._HoldKey, "execute", lambda self: None)
    monkeypatch.setattr(
        press_key_module, "_apply_variation", lambda duration, variation: duration + variation
    )
    monkeypatch.setattr(press_key_module.Timing, "wait", lambda self, duration: durations.append(duration))
    monkeypatch.setattr(
        press_key_module, "_ReleaseKey", lambda key, physics: SimpleNamespace(execute = lambda: None)
    )
    _PressKey(
        "a", physics = KeyboardPhysics(press_duration = 0.2, press_duration_variation = 0.1)
    ).execute()
    assert durations == [pytest.approx(0.3)]

def test_press_key_rejects_an_invalid_key():
    with pytest.raises(KeyError): _PressKey("not_a_real_key")

def test_press_key_still_releases_if_the_hold_itself_is_interrupted(monkeypatch):
    calls = []

    class Interrupted(Exception): pass

    def hold_interrupts(self):
        calls.append("HOLD")
        raise Interrupted()

    monkeypatch.setattr(hold_key_module._HoldKey, "execute", hold_interrupts)
    monkeypatch.setattr(
        release_key_module, "_send_key", lambda key, key_released = False: calls.append("UP")
    )
    with pytest.raises(Interrupted): _PressKey("a").execute()
    assert calls == ["HOLD", "UP"]

def test_press_key_releases_if_its_duration_wait_is_interrupted(monkeypatch):
    calls = []

    class Interrupted(Exception): pass

    monkeypatch.setattr(hold_key_module._HoldKey, "execute", lambda self: calls.append("HOLD"))

    def interrupt_wait(self, duration):
        calls.append(("WAIT", duration))
        raise Interrupted

    monkeypatch.setattr(press_key_module.Timing, "wait", interrupt_wait)
    monkeypatch.setattr(
        press_key_module,
        "_ReleaseKey",
        lambda key, physics: SimpleNamespace(execute = lambda: calls.append("RELEASE"))
    )
    with pytest.raises(Interrupted):
        _PressKey("a", physics = KeyboardPhysics(press_duration = 0.2)).execute()
    assert calls == ["HOLD", ("WAIT", 0.2), "RELEASE"]

def test_hotkey_presses_and_releases_every_key_on_a_normal_run(monkeypatch):
    calls = []
    monkeypatch.setattr(
        hold_key_module._HoldKey, "execute", lambda self: calls.append(("HOLD", self.key))
    )
    monkeypatch.setattr(
        release_key_module._ReleaseKey, "execute", lambda self: calls.append(("RELEASE", self.key))
    )
    _Hotkey("ctrl", "shift", "esc").execute()
    assert calls == [
        ("HOLD", "ctrl"),
        ("HOLD", "shift"),
        ("HOLD", "esc"),
        ("RELEASE", "esc"),
        ("RELEASE", "shift"),
        ("RELEASE", "ctrl")
    ]

def test_hotkey_variation_paths(monkeypatch):
    class FakeTiming:
        waits = []

        def wait(self, duration): self.waits.append(duration)

    monkeypatch.setattr(hotkey_module, "_get_virtual_key_code", lambda _: (65, 0))
    monkeypatch.setattr(hotkey_module, "_apply_variation", lambda *_: 0)
    monkeypatch.setattr(hotkey_module, "Timing", FakeTiming)
    held_keys = []
    monkeypatch.setattr(
        hotkey_module,
        "_HoldKey",
        lambda key, physics: SimpleNamespace(execute = lambda: held_keys.append(("hold", key)))
    )
    monkeypatch.setattr(
        hotkey_module,
        "_ReleaseKey",
        lambda key, physics: SimpleNamespace(execute = lambda: held_keys.append(("release", key)))
    )
    hotkey_module._Hotkey(
        "ctrl",
        "a",
        physics = KeyboardPhysics(
            hotkey_delay = 1,
            hotkey_delay_variation = 1,
            press_duration = 1,
            press_duration_variation = 1
        )
    ).execute()
    assert held_keys == [("hold", "ctrl"), ("hold", "a"), ("release", "a"), ("release", "ctrl")]

def test_hotkey_stops_before_holding_keys_when_cancelled(monkeypatch):
    held_keys = []
    stop_event = threading.Event()
    stop_event.set()
    monkeypatch.setattr(hotkey_module, "_get_virtual_key_code", lambda _: (65, 0))
    monkeypatch.setattr(
        hotkey_module, "_HoldKey", lambda *args: SimpleNamespace(execute = lambda: held_keys.append(args))
    )
    assert _Hotkey("a").execute(stop_event = stop_event) is None
    assert held_keys == []

def test_hotkey_rejects_invalid_key_name_up_front():
    with pytest.raises(KeyError): _Hotkey("ctrl", "not_a_real_key").execute()

def test_hotkey_releases_only_the_keys_it_actually_held_in_reverse_order(monkeypatch):
    calls = []

    class Interrupted(Exception): pass

    def hold_that_interrupts_on_third_key(self):
        calls.append(("HOLD", self.key))
        if self.key == "esc": raise Interrupted()

    monkeypatch.setattr(hold_key_module._HoldKey, "execute", hold_that_interrupts_on_third_key)
    monkeypatch.setattr(
        release_key_module._ReleaseKey, "execute", lambda self: calls.append(("RELEASE", self.key))
    )
    with pytest.raises(Interrupted): _Hotkey("ctrl", "shift", "esc").execute()
    held = [key for action, key in calls if action == "HOLD"]
    released = [key for action, key in calls if action == "RELEASE"]
    assert held == ["ctrl", "shift", "esc"]
    assert released == ["shift", "ctrl"]

@given(
    text = strategies.text(min_size = 0, max_size = 100),
    error_chance = strategies.floats(min_value = 0, max_value = 1, allow_nan = False),
    delayed_chance = strategies.floats(min_value = 0, max_value = 1, allow_nan = False)
)
@settings(deadline = None)
def test_write_produces_correct_text(text, error_chance, delayed_chance, fake_keyboard, monkeypatch):
    monkeypatch.setattr(write_module.Timing, "wait", lambda self, duration: None)
    fake_keyboard.text = ""
    fake_keyboard.cursor = 0
    physics = KeyboardPhysics(
        typing_error_chance = error_chance,
        typing_error_delayed_realization_chance = delayed_chance,
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0,
        press_duration_variation = 0,
        typing_error_correction_delay = 0,
        typing_error_correction_delay_variation = 0
    )
    _write._Write(text, physics = physics).execute()
    assert fake_keyboard.text == text

@pytest.mark.parametrize(
    "modifiers, delay_variation, expected_delay, expected_events",
    [
        (
            1,
            0.5,
            0.3,
            [
                ("hold", "left_shift", 0),
                ("wait", 0.3),
                ("press", (65, 0), 0),
                ("release", "left_shift", 0)
            ]
        ),
        (
            6,
            0,
            0.2,
            [
                ("hold", "left_ctrl", 0),
                ("wait", 0.2),
                ("hold", "left_alt", 0),
                ("wait", 0.2),
                ("press", (65, 0), 0),
                ("release", "left_alt", 0),
                ("release", "left_ctrl", 0)
            ]
        )
    ],
    ids = ["shift", "control-and-alt"]
)
def test_write_applies_hotkey_delay_between_modifier_keys(
    monkeypatch, modifiers, delay_variation, expected_delay, expected_events
):
    events = []
    variations = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    class FakeKey:
        def __init__(self, action, key, physics):
            self.action = action
            self.key = key
            self.physics = physics

        def execute(self): events.append((self.action, self.key, self.physics.press_delay))

    def get_character_action(character): return ord(character.upper()), modifiers

    def create_fake_key(action, key, physics): return FakeKey(action, key, physics)

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(write_module, "_get_character_action", get_character_action)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(
        write_module, "_HoldKey", lambda key, physics: create_fake_key("hold", key, physics)
    )
    monkeypatch.setattr(
        write_module, "_ReleaseKey", lambda key, physics: create_fake_key("release", key, physics)
    )
    monkeypatch.setattr(
        write_module, "_PressKey", lambda key, physics: create_fake_key("press", key, physics)
    )

    def apply_variation(value, variation):
        variations.append((value, variation))
        return expected_delay

    monkeypatch.setattr(write_module, "_apply_variation", apply_variation)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0,
        hotkey_delay = 0.2,
        hotkey_delay_variation = delay_variation
    )
    write_module._Write("a", physics = physics).execute()
    assert events == expected_events
    expected_variations = [(0.2, 0.5)] * expected_events.count(("wait", 0.3))
    assert variations == expected_variations

@pytest.mark.parametrize(
    "delay_variation, expected_delay", [(0, 0.2), (0.5, 0.3)], ids = ["fixed", "varied"]
)
def test_write_delays_digits_and_symbols_but_not_letters_spaces_commas_or_periods(
    monkeypatch, delay_variation, expected_delay
):
    events = []
    variations = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(
        write_module, "_send_unicode_key_down", lambda character: events.append(("down", character))
    )
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda character: events.append(("up", character))
    )

    def apply_variation(value, variation):
        variations.append((value, variation))
        return expected_delay if (value, variation) == (0.2, delay_variation) else value

    monkeypatch.setattr(write_module, "_apply_variation", apply_variation)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_duration = 0,
        typing_special_character_delay = 0.2,
        typing_special_character_delay_variation = delay_variation
    )
    text = "a1 ,.?b"
    write_module._Write(text, physics = physics, use_unicode = True).execute()
    assert [character for action, character in events if action == "down"] == list(text)
    for character in ("1", "?"):
        key_down_index = events.index(("down", character))
        key_up_index = events.index(("up", character))
        assert events[key_down_index - 1] == ("wait", expected_delay)
        assert events[key_up_index + 1] == ("wait", expected_delay)
    assert events.count(("wait", expected_delay)) == 4
    expected_variation_calls = 4 if delay_variation > 0 else 0
    assert variations.count((0.2, delay_variation)) == expected_variation_calls

@pytest.mark.parametrize(
    "physics", [KEYBOARD_SLOW, KEYBOARD_NORMAL, KEYBOARD_FAST], ids = ["slow", "normal", "fast"]
)
def test_keyboard_presets_enable_special_character_delays(physics):
    assert physics.typing_special_character_delay > 0
    assert physics.typing_special_character_delay_variation > 0

@pytest.mark.parametrize(
    "field", ["typing_special_character_delay", "typing_special_character_delay_variation"]
)
def test_keyboard_physics_rejects_negative_special_character_delays(field):
    with pytest.raises(ValueError): KeyboardPhysics(**{field: -0.1})

@example(text = "the quick brown fox jumps over a lazy dog, more than once, on purpose")
@given(text = strategies.text(min_size = 50, max_size = 100))
@settings(deadline = None, max_examples = 15)
def test_write_still_correct_with_near_certain_errors_and_delayed_realization(text, fake_keyboard):
    fake_keyboard.text = ""
    fake_keyboard.cursor = 0
    physics = KeyboardPhysics(
        typing_error_chance = 0.95,
        typing_error_delayed_realization_chance = 0.95,
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0,
        press_duration_variation = 0,
        typing_error_correction_delay = 0,
        typing_error_correction_delay_variation = 0
    )
    _write._Write(text, physics = physics).execute()
    assert fake_keyboard.text == text

def test_write_typing_error_and_delay_variation(monkeypatch):
    class FakeTiming:
        waits = []

        def wait(self, duration): self.waits.append(duration)

    writer = write_module._Write(
        "x",
        KeyboardPhysics(
            press_delay = 1,
            press_delay_variation = 1,
            typing_error_correction_delay = 1,
            typing_error_correction_delay_variation = 1
        )
    )
    monkeypatch.setattr(write_module, "_apply_variation", lambda *_: 0)
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _layout: None)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: None)
    monkeypatch.setattr(write_module, "_send_unicode_key_down", lambda *_: None)
    monkeypatch.setattr(write_module, "_send_unicode_key_up", lambda *_: None)
    monkeypatch.setattr(
        write_module,
        "_PressKey",
        lambda *arguments, **keyword_arguments: SimpleNamespace(execute = lambda: None)
    )
    writer._wait_press_delay(FakeTiming())
    assert writer._simulate_typing_error(
        0, "x", FakeTiming(), writer.physics, writer.physics, incorrect_text = "y"
    ) == 1

def test_write_applies_press_duration_to_unicode_input(monkeypatch):
    events = []

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(
        write_module, "_send_unicode_key_down", lambda character: events.append(("down", character))
    )
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda character: events.append(("up", character))
    )
    monkeypatch.setattr(write_module, "_apply_variation", lambda *_arguments: 0.3)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0.2,
        press_duration_variation = 0.1,
        hotkey_delay = 0
    )
    write_module._Write("😀", physics = physics, use_unicode = True).execute()
    assert events == [("down", "😀"), ("wait", 0.3), ("up", "😀")]

def test_write_releases_unicode_key_when_duration_wait_fails(monkeypatch):
    events = []

    class FailedTiming:
        def wait(self, _duration): raise RuntimeError("wait failed")

    monkeypatch.setattr(
        write_module, "_send_unicode_key_down", lambda character: events.append(("down", character))
    )
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda character: events.append(("up", character))
    )
    writer = write_module._Write(
        "a", physics = KeyboardPhysics(press_duration = 0.1), use_unicode = True
    )
    with pytest.raises(RuntimeError, match = "wait failed"): writer._type_character("a", FailedTiming())
    assert events == [("down", "a"), ("up", "a")]

def test_write_simulates_emulatable_keys_by_default(monkeypatch, fake_keyboard):
    physical_keys = []

    class FakePressKey:
        def __init__(self, key, physics):
            self.key = key
            self.physics = physics

        def execute(self):
            physical_keys.append((self.key, self.physics))
            fake_keyboard.send_unicode("A")

    class FakeTiming:
        def wait(self, _duration): pass

    monkeypatch.setattr(write_module, "Timing", FakeTiming)
    monkeypatch.setattr(
        write_module,
        "_get_character_action",
        lambda character, _layout = None: (65, 1) if character == "A" else None
    )
    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0.2,
        press_duration_variation = 0.1,
        hotkey_delay = 0
    )
    write_module._Write("AΩ", physics = physics).execute()
    assert len(physical_keys) == 1
    key_code, physical_physics = physical_keys[0]
    assert key_code == (65, 1)
    assert physical_physics.press_duration == 0.2
    assert physical_physics.press_duration_variation == 0.1
    assert physical_physics.press_delay == 0
    assert physical_physics.auto_repeat is False
    assert fake_keyboard.text == "AΩ"

def test_write_can_always_use_unicode(monkeypatch, fake_keyboard):
    def unexpected_lookup(_character): raise AssertionError("physical lookup should not run")

    monkeypatch.setattr(write_module, "_get_character_action", unexpected_lookup)
    monkeypatch.setattr(write_module, "_send_unicode_key_down", lambda text: None)
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda text: fake_keyboard.send_unicode(text)
    )
    physics = KeyboardPhysics(
        press_delay = 0, press_delay_variation = 0, press_duration = 0, press_duration_variation = 0
    )
    write_module._Write("AΩ", physics = physics, use_unicode = True).execute()
    assert fake_keyboard.text == "AΩ"

@pytest.mark.parametrize("initial_caps_lock", (False, True))
def test_write_corrects_mixed_case_after_simulated_caps_lock_error(monkeypatch, initial_caps_lock):
    typed_text = []
    caps_lock_active = [initial_caps_lock]
    caps_lock_presses = []

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self):
            match self.key:
                case "caps_lock":
                    caps_lock_presses.append(self.key)
                    caps_lock_active[0] = not caps_lock_active[0]
                case "backspace": typed_text.pop()
                case _:
                    virtual_key, modifiers = self.key
                    character = chr(virtual_key).lower()
                    if character.isalpha():
                        shift_active = bool(modifiers & 1) ^ caps_lock_active[0]
                        character = character.upper() if shift_active else character
                    typed_text.append(character)

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: caps_lock_active[0])
    monkeypatch.setattr(
        write_module,
        "_get_character_action",
        lambda character, *_: (ord(character.upper()), int(character.isupper()))
    )
    monkeypatch.setattr(write_module.Timing, "wait", lambda *_: None)
    physics = KeyboardPhysics(
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0,
        press_duration_variation = 0,
        hotkey_delay = 0,
        typing_caps_lock_error_chance = 1,
        typing_error_delayed_realization_chance = 1
    )
    write_module._Write("By", physics = physics).execute()
    assert typed_text == ["B", "y"]
    assert caps_lock_active[0] is initial_caps_lock
    assert len(caps_lock_presses) == (4 if initial_caps_lock else 0)

@pytest.mark.parametrize(
    "random_values, expected",
    [((0.9, 0.9), None), ((0.1, 0.9), "<7"), ((0.1, 0.1), "<8"), ((0.9, 0.1), "*")]
)
def test_write_applies_typing_errors_independently_to_chord_keys(monkeypatch, random_values, expected):
    shift_key = _PhysicalKey("left_shift", 42, ((0, 0, 1, 1),), "main", False)
    number_key = _PhysicalKey("7", 8, ((1, 0, 1, 1),), "main")
    nearby_shift_key = _PhysicalKey("less_than", 44, ((0, 1, 1, 1),), "main")
    nearby_number_key = _PhysicalKey("8", 9, ((2, 0, 1, 1),), "main")
    layout_characters = {8: ("7", "/"), 9: ("8", "*"), 44: ("<", ">")}
    keyboard_map = _KeyboardMap(
        (shift_key, number_key, nearby_shift_key, nearby_number_key), layout_characters
    )
    monkeypatch.setattr(
        keyboard_map,
        "_select_neighbor",
        lambda scan_code, _: {42: nearby_shift_key, 8: nearby_number_key}[scan_code]
    )
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: (0x37, 1))
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: keyboard_map)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: number_key)
    monkeypatch.setattr(
        write_module,
        "_unicode_character_for_key_with_modifiers",
        lambda scan_code, _, modifiers: layout_characters[scan_code][bool(modifiers & 1)]
    )
    random_values = iter(random_values)
    monkeypatch.setattr(write_module.random, "random", lambda: next(random_values))
    writer = write_module._Write("/", physics = KeyboardPhysics(typing_error_chance = 0.5))
    assert writer._get_typing_error_text("/") == expected

def test_write_can_fall_back_to_unicode_for_unavailable_physical_mappings(monkeypatch):
    writer = write_module._Write("A", physics = KeyboardPhysics(typing_error_chance = 0.5))
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: (65, 1))
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: None)
    monkeypatch.setattr(
        writer, "_get_unicode_typing_error_text", lambda character: f"fallback:{character}"
    )
    assert writer._get_typing_error_text("A") == "fallback:A"
    keyboard_map = SimpleNamespace(keys = (), layout_characters = {})
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: keyboard_map)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: None)
    assert writer._get_typing_error_text("A") == "fallback:A"
    keyboard_map.keys = (_PhysicalKey("a", 30, ((0, 0, 1, 1),), "main"),)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: keyboard_map.keys[0])
    assert writer._get_typing_error_text("A") == "fallback:A"

def test_write_uses_unicode_error_generation_when_requested(monkeypatch):
    writer = write_module._Write(
        "A", physics = KeyboardPhysics(typing_error_chance = 0.5), use_unicode = True
    )
    monkeypatch.setattr(
        writer, "_get_unicode_typing_error_text", lambda character: f"unicode:{character}"
    )
    assert writer._get_typing_error_text("A") == "unicode:A"

def test_write_simulates_missing_shift_modifier_error(monkeypatch):
    shift_key = _PhysicalKey("left_shift", 42, ((0, 0, 1, 1),), "main", False)
    source_key = _PhysicalKey("a", 30, ((1, 0, 1, 1),), "main")
    keyboard_map = SimpleNamespace(
        keys = (shift_key, source_key), layout_characters = {}, _select_neighbor = lambda *_: None
    )
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: (65, 1))
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: keyboard_map)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: source_key)
    monkeypatch.setattr(
        write_module,
        "_unicode_character_for_key_with_modifiers",
        lambda _scan_code, _layout, modifiers: "A" if modifiers else "a"
    )
    monkeypatch.setattr(write_module.random, "random", lambda: 0.1)
    writer = write_module._Write(
        "A", physics = KeyboardPhysics(typing_error_chance = 0, typing_modifier_error_chance = 0.5)
    )
    assert writer._get_typing_error_text("A") == "a"

def test_write_uses_unicode_fallback_when_a_modifier_key_is_missing(monkeypatch):
    source_key = _PhysicalKey("a", 30, ((1, 0, 1, 1),), "main")
    keyboard_map = SimpleNamespace(
        keys = (source_key,), layout_characters = {}, _select_neighbor = lambda *_: None
    )
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: (65, 1))
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: keyboard_map)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: source_key)
    monkeypatch.setattr(write_module.random, "random", lambda: 0.9)
    writer = write_module._Write(
        "A", physics = KeyboardPhysics(typing_error_chance = 0, typing_modifier_error_chance = 0.5)
    )
    monkeypatch.setattr(writer, "_get_unicode_typing_error_text", lambda _character: "fallback")
    assert writer._get_typing_error_text("A") == "fallback"

def test_write_caps_lock_correction_handles_typing_errors_at_the_end(monkeypatch):
    caps_lock_presses = []
    corrections = []

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self): caps_lock_presses.append(self.key)

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    writer = write_module._Write("ab")
    monkeypatch.setattr(writer, "_get_typing_error_text", lambda _character: "x")
    monkeypatch.setattr(
        writer,
        "_simulate_typing_error",
        lambda index, *_arguments, **_keyword_arguments: len(writer.text)
    )
    monkeypatch.setattr(
        writer, "_correct_with_backspace", lambda *arguments: corrections.append(arguments)
    )
    timing = SimpleNamespace()
    physics = KeyboardPhysics()
    assert writer._simulate_caps_lock_error(0, timing, physics, physics) == len(writer.text)
    assert caps_lock_presses == ["caps_lock"]
    assert corrections[0][0:3] == ("a", 0, 1)

def test_write_applies_typing_error_to_alt_gr_as_right_alt(monkeypatch):
    right_alt_key = _PhysicalKey("right_alt", 364, ((10, 0, 1.25, 1),), "main", False)
    source_key = _PhysicalKey("e", 18, ((4, 3, 1, 1),), "main")
    neighboring_key = _PhysicalKey("right_ctrl", 285, ((13.75, 0, 1.25, 1),), "main", False)
    keyboard_map = _KeyboardMap(
        (right_alt_key, source_key, neighboring_key), {18: ("e", "€"), 285: ("<", ">")}
    )
    selected_scan_codes = []

    def select_neighbor(scan_code, _layout_characters):
        selected_scan_codes.append(scan_code)
        return neighboring_key

    monkeypatch.setattr(keyboard_map, "_select_neighbor", select_neighbor)
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_character_action", lambda *_: (ord("E"), 6))
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _: keyboard_map)
    monkeypatch.setattr(write_module, "_get_key_by_virtual_key", lambda *_: source_key)
    monkeypatch.setattr(
        write_module,
        "_unicode_character_for_key_with_modifiers",
        lambda scan_code, _, modifiers: (
            "€"
            if scan_code == 18 and modifiers == 6
            else "e" if scan_code == 18
            else "<" if scan_code == 285
            else None
        )
    )
    random_values = iter((0.1, 0.9, 0.9, 0.9))
    monkeypatch.setattr(write_module.random, "random", lambda: next(random_values))
    writer = write_module._Write("€", physics = KeyboardPhysics(typing_error_chance = 0.5))
    assert writer._get_typing_error_text("€") == "<e"
    assert selected_scan_codes == [right_alt_key.scan_code]

def test_write_corrects_multi_character_physical_key_errors(monkeypatch):
    typed_characters = []

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self):
            if self.key == "backspace": typed_characters.pop()

    class FakeTiming:
        def wait(self, _duration): pass

    writer = write_module._Write("/", physics = KeyboardPhysics(typing_error_correction_delay = 0))
    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(
        writer, "_type_character", lambda character, _timing: typed_characters.append(character)
    )
    writer._simulate_typing_error(
        0, "/", FakeTiming(), writer.physics, writer.physics, incorrect_text = "<8"
    )
    assert typed_characters == ["/"]

@pytest.mark.parametrize(
    "threshold, extra_characters_typed, expected_correction",
    [(3, 2, "backspace"), (3, 3, "arrows"), (7, 6, "backspace"), (7, 7, "arrows")]
)
def test_write_randomizes_backspace_correction_threshold(
    monkeypatch, threshold, extra_characters_typed, expected_correction
):
    corrections = []

    class FakeTiming:
        def wait(self, _duration): pass

    def choose_threshold(minimum, maximum):
        assert (minimum, maximum) == (3, 7)
        return threshold

    writer = write_module._Write("x", physics = KeyboardPhysics())
    monkeypatch.setattr(write_module.random, "randint", choose_threshold)
    monkeypatch.setattr(writer, "_type_character", lambda *_: None)
    monkeypatch.setattr(writer, "_type_extra_characters", lambda *_: extra_characters_typed)
    monkeypatch.setattr(writer, "_correct_with_backspace", lambda *_: corrections.append("backspace"))
    monkeypatch.setattr(writer, "_correct_with_arrows", lambda *_: corrections.append("arrows"))
    writer._simulate_typing_error(
        0, "x", FakeTiming(), writer.physics, writer.physics, incorrect_text = "y"
    )
    assert corrections == [expected_correction]

@pytest.mark.parametrize("initial_caps_lock", (False, True))
@pytest.mark.parametrize("delayed_chance", (0, 1))
def test_write_corrects_caps_lock_error_and_restores_state(
    monkeypatch, initial_caps_lock, delayed_chance
):
    typed_text = []
    caps_lock_active = [initial_caps_lock]

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self):
            match self.key:
                case "caps_lock": caps_lock_active[0] = not caps_lock_active[0]
                case "backspace": typed_text.pop()

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: caps_lock_active[0])
    monkeypatch.setattr(write_module.Timing, "wait", lambda *_: None)

    def type_character(self, character, _timing, **_keyword_arguments):
        if caps_lock_active[0] and character.isalpha(): character = character.swapcase()
        typed_text.append(character)

    monkeypatch.setattr(write_module._Write, "_type_character", type_character)
    physics = KeyboardPhysics(
        typing_caps_lock_error_chance = 1,
        typing_error_delayed_realization_chance = delayed_chance,
        press_delay = 0,
        press_delay_variation = 0,
        press_duration = 0,
        press_duration_variation = 0
    )
    write_module._Write("ab", physics = physics).execute()
    assert "".join(typed_text) == "ab"
    assert caps_lock_active[0] is initial_caps_lock

def test_write_restores_caps_lock_when_caps_lock_error_handling_fails(monkeypatch):
    caps_lock_active = [True]

    class FakePressKey:
        def __init__(self, key, physics): self.key = key

        def execute(self):
            if self.key == "caps_lock": caps_lock_active[0] = not caps_lock_active[0]

    def fail_typing(self, character, timing): raise RuntimeError("typing failed")

    monkeypatch.setattr(write_module, "_PressKey", FakePressKey)
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: caps_lock_active[0])
    monkeypatch.setattr(write_module._Write, "_type_character", fail_typing)
    physics = KeyboardPhysics(
        typing_caps_lock_error_chance = 1, press_delay = 0, press_delay_variation = 0
    )
    with pytest.raises(RuntimeError, match = "typing failed"):
        write_module._Write("a", physics = physics).execute()
    assert caps_lock_active[0] is True