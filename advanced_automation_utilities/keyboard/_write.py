from ._keyboard_action import _KeyboardAction
from ._hold_key import _HoldKey
from ._release_key import _ReleaseKey
from ._press_key import _PressKey
from ..backend.windows.keyboard._keyboard_input import (
    _send_key, _send_unicode_key_down, _send_unicode_key_up
)
from ..backend.windows.keyboard._keyboard_utilities import _get_virtual_key_code
from ..backend.windows.keyboard._keyboard_layout import (
    _is_caps_lock_active,
    _get_active_keyboard_layout,
    _get_character_action,
    _get_keyboard_layout_map,
    _get_key_by_virtual_key,
    _unicode_character_for_key_with_modifiers
)
from .._utilities import _apply_variation
from ..timing import Timing
from dataclasses import replace
import random
import string

class _Write(_KeyboardAction):
    _FAST_NAVIGATION_SPEED_DIVISOR = 3
    _MINIMUM_BACKSPACE_CORRECTION_LENGTH = 3
    _MAXIMUM_BACKSPACE_CORRECTION_LENGTH = 7

    def __init__(self, text, physics = None, use_unicode = False):
        super().__init__(physics = physics)
        self.text = text
        self.use_unicode = use_unicode
        self._physical_key_physics = replace(
            self.physics,
            press_delay = 0,
            press_delay_variation = 0,
            typing_key_overlap_chance = 0,
            typing_key_overlap_duration = 0,
            typing_key_overlap_duration_variation = 0,
            auto_repeat = False
        )
        self._active_key_presses = []
        self._last_key_press = None
        self._write_elapsed = 0

    def execute(self):
        timing = Timing()
        self._active_key_presses.clear()
        self._last_key_press = None
        self._write_elapsed = 0
        correction_physics, fast_navigation_physics = self._setup_physics()
        initial_caps_lock = _is_caps_lock_active() if not self.use_unicode else False
        caps_lock_error = False
        try:
            if not self.use_unicode:
                if initial_caps_lock:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()
                if self.text and initial_caps_lock and self.physics.typing_caps_lock_error_chance > 0 and random.random() < self.physics.typing_caps_lock_error_chance:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()
                    caps_lock_error = True
            index = 0
            while index < len(self.text):
                if caps_lock_error:
                    index = self._simulate_caps_lock_error(
                        index, timing, correction_physics, fast_navigation_physics
                    )
                    caps_lock_error = False
                    continue
                character = self.text[index]
                incorrect_text = self._get_typing_error_text(character)
                if incorrect_text is not None:
                    index = self._simulate_typing_error(
                        index,
                        character,
                        timing,
                        correction_physics,
                        fast_navigation_physics,
                        incorrect_text
                    )
                    continue
                self._type_character(character, timing)
                if index < len(self.text) - 1: self._wait_press_delay(timing)
                index += 1
            self._wait_for_key_releases(timing)
        finally:
            try: self._release_active_key_presses()
            finally:
                if not self.use_unicode and _is_caps_lock_active() != initial_caps_lock:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()

    def _wait_and_release_due_keys(self, timing, duration):
        if not self._active_key_presses:
            timing.wait(duration)
            self._write_elapsed += duration
            return
        target_time = self._write_elapsed + duration
        while True:
            self._release_due_key_presses()
            if not self._active_key_presses: break
            next_release_time = min(key_press["release_time"] for key_press in self._active_key_presses)
            if next_release_time > target_time: break
            wait_duration = next_release_time - self._write_elapsed
            if wait_duration > 0:
                timing.wait(wait_duration)
                self._write_elapsed = next_release_time
        remaining_duration = target_time - self._write_elapsed
        if remaining_duration > 0:
            timing.wait(remaining_duration)
            self._write_elapsed = target_time
        self._release_due_key_presses()

    def _release_due_key_presses(self):
        for key_press in self._active_key_presses.copy():
            if key_press["release_time"] > self._write_elapsed: continue
            _send_key(key_press["key"], key_released = True)
            self._active_key_presses.remove(key_press)
            if key_press is self._last_key_press: self._last_key_press = None

    def _wait_for_key_releases(self, timing):
        while self._active_key_presses:
            next_release_time = min(key_press["release_time"] for key_press in self._active_key_presses)
            self._wait_and_release_due_keys(timing, max(0, next_release_time - self._write_elapsed))

    def _release_active_key_presses(self):
        for key_press in reversed(self._active_key_presses.copy()):
            _send_key(key_press["key"], key_released = True)
            self._active_key_presses.remove(key_press)
            if key_press is self._last_key_press: self._last_key_press = None

    def _press_key(self, key, timing, physics, allow_overlap = True):
        if self.physics.typing_key_overlap_chance <= 0:
            _PressKey(key, physics = physics).execute()
            return
        virtual_key_result = _get_virtual_key_code(key)
        if not virtual_key_result:
            _PressKey(key, physics = physics).execute()
            return
        virtual_key, modifiers = virtual_key_result
        if not allow_overlap or modifiers or (physics.auto_repeat and physics.press_duration > 0.5):
            self._wait_for_key_releases(timing)
            self._last_key_press = None
            _PressKey(key, physics = physics).execute()
            return
        press_delay = physics.press_delay
        if physics.press_delay_variation > 0:
            press_delay = _apply_variation(press_delay, physics.press_delay_variation)
        self._wait_and_release_due_keys(timing, press_delay)
        if any(key_press["virtual_key"] == virtual_key for key_press in self._active_key_presses):
            self._wait_for_key_releases(timing)
        previous_key_press = self._last_key_press
        if previous_key_press not in self._active_key_presses: previous_key_press = None
        if previous_key_press is not None:
            if random.random() < self.physics.typing_key_overlap_chance:
                overlap_duration = self.physics.typing_key_overlap_duration
                if self.physics.typing_key_overlap_duration_variation > 0:
                    overlap_duration = _apply_variation(
                        overlap_duration, self.physics.typing_key_overlap_duration_variation
                    )
                target_start_time = previous_key_press["release_time"] - overlap_duration
                if target_start_time > self._write_elapsed:
                    self._wait_and_release_due_keys(timing, target_start_time - self._write_elapsed)
            else:
                self._wait_for_key_releases(timing)
        elif self._active_key_presses:
            self._wait_for_key_releases(timing)
        duration = physics.press_duration
        if physics.press_duration_variation > 0:
            duration = _apply_variation(duration, physics.press_duration_variation)
        release_delay = physics.press_delay
        if physics.press_delay_variation > 0:
            release_delay = _apply_variation(release_delay, physics.press_delay_variation)
        _send_key(key, key_released = False)
        key_press = {
            "key": key,
            "virtual_key": virtual_key,
            "release_time": self._write_elapsed + duration + release_delay
        }
        self._active_key_presses.append(key_press)
        self._last_key_press = key_press
        self._release_due_key_presses()

    def _setup_physics(self):
        correction_physics = replace(
            self.physics,
            press_delay = self.physics.typing_error_correction_delay,
            press_delay_variation = self.physics.typing_error_correction_delay_variation,
            typing_key_overlap_chance = 0,
            typing_key_overlap_duration = 0,
            typing_key_overlap_duration_variation = 0
        )
        fast_navigation_physics = replace(
            self.physics,
            press_delay = self.physics.press_delay / self._FAST_NAVIGATION_SPEED_DIVISOR,
            typing_key_overlap_chance = 0,
            typing_key_overlap_duration = 0,
            typing_key_overlap_duration_variation = 0
        )
        return correction_physics, fast_navigation_physics

    def _get_incorrect_unicode_character(self, correct_character):
        possible_characters = string.ascii_letters.replace(correct_character, "")
        return random.choice(possible_characters) if possible_characters else "a"

    def _get_unicode_typing_error_text(self, correct_character):
        error_chance = self.physics.typing_error_chance
        if error_chance <= 0 or random.random() >= error_chance: return None
        return self._get_incorrect_unicode_character(correct_character)

    def _get_typing_error_text(self, correct_character):
        error_chance = self.physics.typing_error_chance
        modifier_error_chance = self.physics.typing_modifier_error_chance
        if error_chance <= 0 and modifier_error_chance <= 0: return None
        if self.use_unicode:
            return self._get_unicode_typing_error_text(correct_character)
        layout = _get_active_keyboard_layout()
        action = _get_character_action(correct_character, layout)
        if action is None: return self._get_unicode_typing_error_text(correct_character)
        keyboard_map = _get_keyboard_layout_map(layout)
        if keyboard_map is None:
            return self._get_unicode_typing_error_text(correct_character)
        virtual_key, modifiers = action
        source_key = _get_key_by_virtual_key(virtual_key, layout)
        if source_key is None:
            return self._get_unicode_typing_error_text(correct_character)
        modifier_key_names = []
        shift_modifier = 1
        if modifiers & shift_modifier:
            modifier_key_names.append((shift_modifier, "left_shift"))
        control_modifier = 2
        alt_modifier = 4
        control_alt_modifier = control_modifier | alt_modifier
        if modifiers & control_alt_modifier == control_alt_modifier:
            modifier_key_names.append((control_alt_modifier, "right_alt"))
        else:
            for modifier, key_name in ((control_modifier, "left_ctrl"), (alt_modifier, "left_alt")):
                if modifiers & modifier: modifier_key_names.append((modifier, key_name))
        modifier_error = False
        if modifier_error_chance > 0 and (modifiers & shift_modifier or modifiers & control_alt_modifier == control_alt_modifier):
            modifier_error = random.random() < modifier_error_chance
        modifier_keys = []
        for modifier, key_name in modifier_key_names:
            modifier_key = next((key for key in keyboard_map.keys if key.name == key_name), None)
            if modifier_key is None:
                return self._get_unicode_typing_error_text(correct_character)
            modifier_keys.append((modifier_key, modifier))
        key_sequence = [*modifier_keys, (source_key, 0)]
        replacements = []
        for key, _ in key_sequence:
            replacement = None
            if error_chance > 0 and random.random() < error_chance:
                replacement = keyboard_map._select_neighbor(
                    key.scan_code, keyboard_map.layout_characters
                )
            replacements.append(replacement)
        if not any(replacements) and not modifier_error: return None
        output = []
        active_modifiers = 0
        for (key, modifier), replacement in zip(modifier_keys, replacements):
            if replacement is not None:
                character = _unicode_character_for_key_with_modifiers(
                    replacement.scan_code, layout, active_modifiers
                )
                if character is not None: output.append(character)
            elif not modifier_error: active_modifiers |= modifier
        source_replacement = replacements[-1]
        output_key = source_replacement or source_key
        character = _unicode_character_for_key_with_modifiers(
            output_key.scan_code, layout, active_modifiers
        )
        if character is not None: output.append(character)
        return "".join(output)

    def _wait_press_delay(self, timing, custom_physics = None):
        physics = custom_physics or self.physics
        delay = physics.press_delay
        if physics.press_delay_variation > 0:
            delay = _apply_variation(delay, physics.press_delay_variation)
        self._wait_and_release_due_keys(timing, delay)

    def _wait_special_character_delay(self, character, timing):
        delay = self.physics.typing_special_character_delay
        if delay <= 0: return
        if character.isalpha() or character.isspace() or character in ",.": return
        if self.physics.typing_special_character_delay_variation > 0:
            delay = _apply_variation(delay, self.physics.typing_special_character_delay_variation)
        self._wait_and_release_due_keys(timing, delay)

    def _press_character_with_modifiers(self, virtual_key, modifiers, timing):
        self._wait_for_key_releases(timing)
        self._last_key_press = None
        modifier_keys = []
        try:
            for bit, key in ((1, "left_shift"), (2, "left_ctrl"), (4, "left_alt")):
                if modifiers & bit:
                    _HoldKey(key, physics = self._physical_key_physics).execute()
                    modifier_keys.append(key)
                    delay = self.physics.hotkey_delay
                    if self.physics.hotkey_delay_variation > 0:
                        delay = _apply_variation(delay, self.physics.hotkey_delay_variation)
                    self._wait_and_release_due_keys(timing, delay)
            _PressKey((virtual_key, 0), physics = self._physical_key_physics).execute()
        finally:
            for key in reversed(modifier_keys):
                _ReleaseKey(key, physics = self._physical_key_physics).execute()

    def _type_character(self, character, timing):
        self._wait_special_character_delay(character, timing)
        action = None if self.use_unicode else _get_character_action(character)
        if action is not None:
            virtual_key, modifiers = action
            if modifiers:
                if self.physics.hotkey_delay > 0:
                    self._press_character_with_modifiers(virtual_key, modifiers, timing)
                else:
                    self._wait_for_key_releases(timing)
                    self._last_key_press = None
                    _PressKey((virtual_key, modifiers), physics = self._physical_key_physics).execute()
            else: self._press_key((virtual_key, 0), timing, self._physical_key_physics)
        else:
            self._wait_for_key_releases(timing)
            self._last_key_press = None
            try:
                _send_unicode_key_down(character)
                duration = self.physics.press_duration
                duration = _apply_variation(duration, self.physics.press_duration_variation)
                self._wait_and_release_due_keys(timing, duration)
            finally: _send_unicode_key_up(character)
        self._wait_special_character_delay(character, timing)

    def _type_extra_characters(self, current_index, timing):
        extra_characters_typed = 0
        while current_index + 1 + extra_characters_typed < len(self.text):
            if random.random() < self.physics.typing_error_delayed_realization_chance:
                self._wait_press_delay(timing)
                self._type_character(self.text[current_index + 1 + extra_characters_typed], timing)
                extra_characters_typed += 1
            else: break
        return extra_characters_typed

    def _correct_with_backspace(
        self,
        correct_character,
        current_index,
        extra_characters_typed,
        timing,
        correction_physics,
        fast_navigation_physics,
        incorrect_character_count = 1
    ):
        for j in range(extra_characters_typed + incorrect_character_count):
            physics = correction_physics if j == 0 else fast_navigation_physics
            self._press_key("backspace", timing, physics)
        self._type_character(correct_character, timing)
        for j in range(extra_characters_typed):
            self._wait_press_delay(timing)
            self._type_character(self.text[current_index + 1 + j], timing)

    def _correct_with_arrows(
        self,
        correct_character,
        extra_characters_typed,
        timing,
        correction_physics,
        fast_navigation_physics,
        incorrect_character_count = 1
    ):
        self._wait_press_delay(timing, custom_physics = correction_physics)
        for _ in range(extra_characters_typed):
            self._press_key("left_arrow", timing, fast_navigation_physics)
        for _ in range(incorrect_character_count):
            self._press_key("backspace", timing, fast_navigation_physics)
        self._type_character(correct_character, timing)
        for _ in range(extra_characters_typed):
            self._press_key("right_arrow", timing, fast_navigation_physics)

    def _simulate_typing_error(
        self,
        index,
        correct_character,
        timing,
        correction_physics,
        fast_navigation_physics,
        incorrect_text
    ):
        for character in incorrect_text: self._type_character(character, timing)
        extra_characters_typed = self._type_extra_characters(index, timing)
        backspace_correction_length = random.randint(
            self._MINIMUM_BACKSPACE_CORRECTION_LENGTH, self._MAXIMUM_BACKSPACE_CORRECTION_LENGTH
        )
        if extra_characters_typed < backspace_correction_length:
            self._correct_with_backspace(
                correct_character,
                index,
                extra_characters_typed,
                timing,
                correction_physics,
                fast_navigation_physics,
                len(incorrect_text)
            )
        else:
            self._correct_with_arrows(
                correct_character,
                extra_characters_typed,
                timing,
                correction_physics,
                fast_navigation_physics,
                len(incorrect_text)
            )
        after_correction_delay = self.physics.typing_error_correction_delay
        if self.physics.typing_error_correction_delay_variation > 0:
            after_correction_delay = _apply_variation(
                after_correction_delay, self.physics.typing_error_correction_delay_variation
            )
        self._wait_and_release_due_keys(timing, after_correction_delay)
        return index + extra_characters_typed + 1

    def _simulate_caps_lock_error(self, index, timing, correction_physics, fast_navigation_physics):
        error_start_index = index
        while index < len(self.text):
            character = self.text[index]
            incorrect_text = self._get_typing_error_text(character)
            if incorrect_text is not None:
                index = self._simulate_typing_error(
                    index,
                    character,
                    timing,
                    correction_physics,
                    fast_navigation_physics,
                    incorrect_text
                )
            else:
                self._type_character(character, timing)
                index += 1
            if index < len(self.text):
                if random.random() >= self.physics.typing_error_delayed_realization_chance: break
                self._wait_press_delay(timing)
        self._press_key("caps_lock", timing, self._physical_key_physics, allow_overlap = False)
        self._correct_with_backspace(
            self.text[error_start_index],
            error_start_index,
            index - error_start_index - 1,
            timing,
            correction_physics,
            fast_navigation_physics
        )
        return index