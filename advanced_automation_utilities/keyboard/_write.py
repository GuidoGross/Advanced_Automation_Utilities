from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from ._press_key import _PressKey
from .._utilities import _apply_variation
from ..task import _ACTIVE_TASK, _is_stop_requested, _should_stop
from ..timing import Timing
from ..backend.windows.keyboard._keyboard_input import (
    _send_key, _send_unicode_key_down, _send_unicode_key_up
)
from ..backend.windows.keyboard._key_repeat import _REPEAT_DELAY
from ..backend.windows.keyboard._keyboard_utilities import (
    _get_virtual_key_code, _SHIFT_MODIFIER, _CONTROL_MODIFIER, _ALT_MODIFIER
)
from ..backend.windows.keyboard._keyboard_layout import (
    _is_caps_lock_active,
    _get_active_keyboard_layout,
    _get_character_action,
    _get_keyboard_layout_map,
    _get_key_by_virtual_key,
    _unicode_character_for_key_with_modifiers
)
from dataclasses import replace
import random
import string

class _Write(_KeyboardAction):
    _FAST_NAVIGATION_SPEED_DIVISOR = 3
    _MINIMUM_BACKSPACE_CORRECTION_LENGTH = 3
    _MAXIMUM_BACKSPACE_CORRECTION_LENGTH = 7
    _ALT_GR_MODIFIER = _CONTROL_MODIFIER | _ALT_MODIFIER
    _MODIFIER_KEYS = (
        (_SHIFT_MODIFIER, "left_shift"), (_CONTROL_MODIFIER, "left_ctrl"), (_ALT_MODIFIER, "left_alt")
    )

    def __init__(self, text, physics = None, use_unicode = False):
        super().__init__(physics = physics)
        self.text = text
        self.use_unicode = use_unicode
        without_overlap = replace(
            self.physics,
            typing_key_overlap_chance = 0,
            typing_key_overlap_duration = 0,
            typing_key_overlap_duration_variation = 0
        )
        self._physical_key_physics = replace(
            without_overlap, press_delay = 0, press_delay_variation = 0, auto_repeat = False
        )
        self._correction_physics = replace(
            without_overlap,
            press_delay = self.physics.typing_error_correction_delay,
            press_delay_variation = self.physics.typing_error_correction_delay_variation
        )
        self._fast_navigation_physics = replace(
            without_overlap, press_delay = self.physics.press_delay / self._FAST_NAVIGATION_SPEED_DIVISOR
        )
        self._active_key_presses = []
        self._last_key_press = None
        self._planned_key_press = None
        self._write_elapsed = 0
        self._cached_typing_error_index = None
        self._cached_typing_error_text = None

    def execute(self, stop_event = None):
        timing = Timing()
        initial_caps_lock = not self.use_unicode and _is_caps_lock_active()
        has_caps_lock_error = False
        index = 0
        try:
            if _is_stop_requested(stop_event):
                return
            if initial_caps_lock:
                self._press_caps_lock()
                if self.text and random.random() < self.physics.typing_caps_lock_error_chance:
                    self._press_caps_lock()
                    has_caps_lock_error = True
            while index < len(self.text) and self._release_keys_if_paused(stop_event):
                if has_caps_lock_error: index = self._simulate_caps_lock_error(index, timing)
                else: index = self._type_next_character(index, timing)
                has_caps_lock_error = False
            self._planned_key_press = None
            self._wait_for_key_releases(timing)
        finally:
            try: self._release_active_key_presses()
            finally:
                if not self.use_unicode and _is_caps_lock_active() != initial_caps_lock:
                    self._press_caps_lock()

    def _press_caps_lock(self):
        _PressKey("caps_lock", self._physical_key_physics).execute()

    def _type_next_character(self, index, timing):
        incorrect_text = self._take_typing_error(index)
        if incorrect_text is not None: return self._simulate_typing_error(index, timing, incorrect_text)
        has_next_character = index < len(self.text) - 1
        next_character = self._get_next_typed_character(index + 1) if has_next_character else None
        self._type_character(self.text[index], timing, next_character, has_next_character)
        return index + 1

    def _type_character(self, character, timing, next_character = None, has_next_character = False):
        action = self._get_key_action(character)
        self._discard_planned_key_press_if_ineligible(action)
        if self._planned_key_press is None and self._can_overlap(action):
            self._wait_press_delay(timing, self._physical_key_physics, action)
        self._wait_special_character_delay(character, timing)
        self._send_character(character, action, timing)
        next_action = self._get_key_action(next_character)
        can_next_overlap = has_next_character and self._can_overlap(next_action)
        if can_next_overlap: self._wait_press_delay(timing, next_action = next_action)
        self._wait_special_character_delay(character, timing)
        if has_next_character and not can_next_overlap: self._wait_press_delay(timing)

    def _get_key_action(self, character):
        return None if self.use_unicode or character is None else _get_character_action(character)

    def _send_character(self, character, action, timing):
        if action is None:
            self._wait_for_key_releases(timing)
            self._send_unicode_character(character, timing)
            return
        _, modifiers = action
        if not modifiers: self._press_key(action, timing, self._physical_key_physics)
        else:
            self._wait_for_key_releases(timing)
            if self.physics.hotkey_delay > 0: self._press_character_with_modifiers(action, timing)
            else: _PressKey(action, self._physical_key_physics).execute()

    def _send_unicode_character(self, character, timing):
        try:
            _send_unicode_key_down(character)
            self._wait_and_release_due_keys(timing, _apply_variation(
                self.physics.press_duration, self.physics.press_duration_variation
            ))
        finally: _send_unicode_key_up(character)

    def _press_character_with_modifiers(self, action, timing):
        virtual_key, modifiers = action
        held_keys = []
        try:
            for modifier, key in self._MODIFIER_KEYS:
                if not modifiers & modifier: continue
                _HoldKey(key, self._physical_key_physics).execute()
                held_keys.append(key)
                self._wait_and_release_due_keys(timing, _apply_variation(
                    self.physics.hotkey_delay, self.physics.hotkey_delay_variation
                ))
            _PressKey((virtual_key, 0), self._physical_key_physics).execute()
        finally:
            for key in reversed(held_keys): _ReleaseKey(key, self._physical_key_physics).execute()

    def _wait_special_character_delay(self, character, timing):
        if self.physics.typing_special_character_delay == 0: return
        if character.isalpha() or character.isspace() or character in ",.": return
        self._wait_and_release_due_keys(timing, _apply_variation(
            self.physics.typing_special_character_delay,
            self.physics.typing_special_character_delay_variation
        ))

    def _release_keys_if_paused(self, stop_event = None):
        task = _ACTIVE_TASK.get()
        if task is not None and task.is_paused:
            self._planned_key_press = None
            self._release_active_key_presses()
        return not _should_stop(stop_event)

    def _wait_active_interval(self, timing, duration):
        task = _ACTIVE_TASK.get()
        if task is None:
            timing.wait(duration)
            return True
        return task._wait_with_pause(duration, return_on_pause = True) or self._release_keys_if_paused()

    def _wait_and_release_due_keys(self, timing, duration):
        if not self._release_keys_if_paused(): return
        if self._planned_key_press is not None and self._planned_key_press["start_time"] is not None:
            duration = max(0, min(duration, self._planned_key_press["start_time"] - self._write_elapsed))
        if not self._active_key_presses:
            timing.wait(duration)
            self._write_elapsed += duration
            return
        target_time = self._write_elapsed + duration
        while True:
            self._release_due_key_presses()
            if not self._active_key_presses: break
            if _is_stop_requested():
                return
            next_release_time = self._get_next_release_time()
            if next_release_time > target_time: break
            if next_release_time > self._write_elapsed:
                if not self._wait_active_interval(timing, next_release_time - self._write_elapsed): return
                if not self._active_key_presses: break
                self._write_elapsed = next_release_time
        remaining_duration = target_time - self._write_elapsed
        if remaining_duration > 0 and not _is_stop_requested():
            if not self._wait_active_interval(timing, remaining_duration): return
            self._write_elapsed = target_time
        self._release_due_key_presses()

    def _wait_for_key_releases(self, timing):
        while self._active_key_presses:
            if _is_stop_requested():
                self._release_active_key_presses()
                return
            self._wait_and_release_due_keys(
                timing, max(0, self._get_next_release_time() - self._write_elapsed)
            )

    def _get_next_release_time(self):
        return min(key_press["release_time"] for key_press in self._active_key_presses)

    def _release_due_key_presses(self):
        for key_press in self._active_key_presses.copy():
            if key_press["release_time"] <= self._write_elapsed: self._release_key_press(key_press)

    def _release_active_key_presses(self):
        for key_press in reversed(self._active_key_presses.copy()): self._release_key_press(key_press)

    def _release_key_press(self, key_press):
        _send_key(key_press["key"], key_released = True)
        self._active_key_presses.remove(key_press)
        if key_press is self._last_key_press: self._last_key_press = None

    def _press_key(self, key, timing, physics, allow_overlap = True):
        if _is_stop_requested(): return
        virtual_key, modifiers = _get_virtual_key_code(key)
        if (
            not allow_overlap
            or modifiers
            or self.physics.typing_key_overlap_chance == 0
            or (physics.auto_repeat and physics.press_duration > _REPEAT_DELAY)
        ):
            self._planned_key_press = None
            self._wait_for_key_releases(timing)
            _PressKey(key, physics).execute()
            return
        self._wait_before_key_press(virtual_key, timing, physics)
        duration = _apply_variation(physics.press_duration, physics.press_duration_variation)
        release_delay = self._get_press_delay(physics)
        if _is_stop_requested(): return
        _send_key(key, key_released = False)
        self._last_key_press = {
            "key": key,
            "virtual_key": virtual_key,
            "release_time": self._write_elapsed + duration + release_delay
        }
        self._active_key_presses.append(self._last_key_press)
        self._release_due_key_presses()

    def _wait_before_key_press(self, virtual_key, timing, physics):
        planned_key_press = self._planned_key_press
        self._planned_key_press = None
        if planned_key_press is not None and planned_key_press["virtual_key"] != virtual_key:
            planned_key_press = None
        press_delay = self._get_press_delay(physics)
        if any(key_press["virtual_key"] == virtual_key for key_press in self._active_key_presses):
            if planned_key_press is None: self._wait_and_release_due_keys(timing, press_delay)
            self._wait_for_key_releases(timing)
            press_delay = 0
        if planned_key_press is not None:
            if planned_key_press["start_time"] is None: self._wait_for_key_releases(timing)
            else: self._release_due_key_presses()
            return
        overlap_start_time = self._choose_overlap_start_time()
        if overlap_start_time is not None:
            self._wait_and_release_due_keys(timing, overlap_start_time - self._write_elapsed)
            return
        self._wait_and_release_due_keys(timing, press_delay)
        self._wait_for_key_releases(timing)

    def _wait_press_delay(self, timing, physics = None, next_action = None):
        start_time = None if next_action is None else self._plan_key_press(next_action)
        if start_time is None: duration = self._get_press_delay(physics or self.physics)
        else: duration = start_time - self._write_elapsed
        self._wait_and_release_due_keys(timing, duration)

    def _plan_key_press(self, action):
        virtual_key, modifiers = action
        if modifiers or self._last_key_press is None: return None
        is_same_key = virtual_key == self._last_key_press["virtual_key"]
        start_time = None if is_same_key else self._choose_overlap_start_time()
        self._planned_key_press = {
            "virtual_key": virtual_key,
            "start_time": start_time
        }
        return start_time

    def _choose_overlap_start_time(self):
        if self._last_key_press is None: return None
        if random.random() >= self.physics.typing_key_overlap_chance: return None
        start_time = self._last_key_press["release_time"] - _apply_variation(
            self.physics.typing_key_overlap_duration, self.physics.typing_key_overlap_duration_variation
        )
        return start_time if start_time > self._write_elapsed else None

    def _can_overlap(self, action):
        return (
            action is not None
            and not action[1]
            and self._last_key_press is not None
            and action[0] != self._last_key_press["virtual_key"]
        )

    def _discard_planned_key_press_if_ineligible(self, action):
        if self._planned_key_press is None: return
        if action is None or action[1] or action[0] != self._planned_key_press["virtual_key"]:
            self._planned_key_press = None

    def _get_press_delay(self, physics):
        return _apply_variation(physics.press_delay, physics.press_delay_variation)

    def _take_typing_error(self, index):
        if self._cached_typing_error_index != index: return self._get_typing_error_text(self.text[index])
        self._cached_typing_error_index = None
        return self._cached_typing_error_text

    def _get_next_typed_character(self, index):
        incorrect_text = self._get_typing_error_text(self.text[index])
        self._cached_typing_error_index = index
        self._cached_typing_error_text = incorrect_text
        if incorrect_text is None: return self.text[index]
        return incorrect_text[0] if incorrect_text else None

    def _get_typing_error_text(self, correct_character):
        if self.use_unicode: return self._get_unicode_typing_error_text(correct_character)
        if self.physics.typing_error_chance == 0 and self.physics.typing_modifier_error_chance == 0:
            return None
        layout = _get_active_keyboard_layout()
        action = _get_character_action(correct_character, layout)
        source_key = None if action is None else _get_key_by_virtual_key(action[0], layout)
        if source_key is None: return self._get_unicode_typing_error_text(correct_character)
        _, modifiers = action
        keyboard_map = _get_keyboard_layout_map(layout)
        modifier_keys = self._get_modifier_keys(keyboard_map, modifiers)
        has_modifier_error = (
            (modifiers & _SHIFT_MODIFIER or modifiers & self._ALT_GR_MODIFIER == self._ALT_GR_MODIFIER)
            and random.random() < self.physics.typing_modifier_error_chance
        )
        modifier_replacements = [
            self._choose_replacement_key(keyboard_map, key) for key, _ in modifier_keys
        ]
        source_replacement = self._choose_replacement_key(keyboard_map, source_key)
        if not has_modifier_error and source_replacement is None and not any(modifier_replacements):
            return None
        typed_keys = []
        active_modifiers = 0
        for (_, modifier), replacement in zip(modifier_keys, modifier_replacements):
            if replacement is not None: typed_keys.append((replacement, active_modifiers))
            elif not has_modifier_error: active_modifiers |= modifier
        typed_keys.append((source_replacement or source_key, active_modifiers))
        characters = [
            _unicode_character_for_key_with_modifiers(key.scan_code, layout, key_modifiers)
            for key, key_modifiers in typed_keys
        ]
        return "".join(character for character in characters if character is not None)

    def _get_unicode_typing_error_text(self, correct_character):
        if random.random() >= self.physics.typing_error_chance: return None
        return random.choice(string.ascii_letters.replace(correct_character, ""))

    def _get_modifier_keys(self, keyboard_map, modifiers):
        if modifiers & self._ALT_GR_MODIFIER == self._ALT_GR_MODIFIER:
            modifier_keys = ((_SHIFT_MODIFIER, "left_shift"), (self._ALT_GR_MODIFIER, "right_alt"))
        else: modifier_keys = self._MODIFIER_KEYS
        return [
            (next(key for key in keyboard_map.keys if key.name == name), modifier)
            for modifier, name in modifier_keys if modifiers & modifier
        ]

    def _choose_replacement_key(self, keyboard_map, key):
        if random.random() >= self.physics.typing_error_chance: return None
        return keyboard_map._select_neighbor(key.scan_code)

    def _simulate_typing_error(self, index, timing, incorrect_text, schedule_next_character = True):
        for character in incorrect_text: self._type_character(character, timing)
        extra_characters_typed = self._type_extra_characters(index, timing)
        backspace_correction_length = random.randint(
            self._MINIMUM_BACKSPACE_CORRECTION_LENGTH, self._MAXIMUM_BACKSPACE_CORRECTION_LENGTH
        )
        if extra_characters_typed < backspace_correction_length:
            self._correct_with_backspace(index, extra_characters_typed, timing, len(incorrect_text))
        else: self._correct_with_arrows(index, extra_characters_typed, timing, len(incorrect_text))
        next_index = index + extra_characters_typed + 1
        next_action = None
        if schedule_next_character and next_index < len(self.text):
            next_action = self._get_key_action(self._get_next_typed_character(next_index))
        self._wait_press_delay(timing, self._correction_physics, next_action)
        return next_index

    def _simulate_caps_lock_error(self, index, timing):
        error_start_index = index
        while index < len(self.text) and not _is_stop_requested():
            incorrect_text = self._take_typing_error(index)
            if incorrect_text is None:
                self._type_character(self.text[index], timing)
                index += 1
            else:
                index = self._simulate_typing_error(
                    index, timing, incorrect_text, schedule_next_character = False
                )
            if index == len(self.text): break
            if random.random() >= self.physics.typing_error_delayed_realization_chance: break
            next_action = self._get_key_action(self._get_next_typed_character(index))
            self._wait_press_delay(timing, next_action = next_action)
        self._press_key("caps_lock", timing, self._physical_key_physics, allow_overlap = False)
        self._correct_with_backspace(error_start_index, index - error_start_index - 1, timing)
        return index

    def _type_extra_characters(self, index, timing):
        next_index = index + 1
        while next_index < len(self.text) and not _is_stop_requested():
            if random.random() >= self.physics.typing_error_delayed_realization_chance: break
            self._type_after_press_delay(self.text[next_index], timing)
            next_index += 1
        return next_index - index - 1

    def _type_after_press_delay(self, character, timing):
        self._wait_press_delay(timing, next_action = self._get_key_action(character))
        self._type_character(character, timing)

    def _correct_with_backspace(
        self, index, extra_characters_typed, timing, incorrect_character_count = 1
    ):
        for press_index in range(extra_characters_typed + incorrect_character_count):
            physics = self._correction_physics if press_index == 0 else self._fast_navigation_physics
            self._press_key("backspace", timing, physics)
        self._type_character(self.text[index], timing)
        for character in self.text[index + 1:index + 1 + extra_characters_typed]:
            self._type_after_press_delay(character, timing)

    def _correct_with_arrows(self, index, extra_characters_typed, timing, incorrect_character_count = 1):
        left_arrow = _get_virtual_key_code("left_arrow")
        self._wait_press_delay(timing, self._correction_physics, left_arrow)
        for _ in range(extra_characters_typed):
            self._press_key("left_arrow", timing, self._fast_navigation_physics)
        for _ in range(incorrect_character_count):
            self._press_key("backspace", timing, self._fast_navigation_physics)
        self._type_character(self.text[index], timing)
        for _ in range(extra_characters_typed):
            self._press_key("right_arrow", timing, self._fast_navigation_physics)