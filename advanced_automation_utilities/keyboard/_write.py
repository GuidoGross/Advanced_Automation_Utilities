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
from ..task import _ACTIVE_TASK
from .._kill_switch_event import KILL_SWITCH_EVENT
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
        self._planned_key_press = None
        self._write_elapsed = 0
        self._cached_typing_error_index = None
        self._cached_typing_error_text = None

    def execute(self, stop_event = None):
        timing = Timing()
        task = _ACTIVE_TASK.get()
        self._active_key_presses.clear()
        self._last_key_press = None
        self._planned_key_press = None
        self._write_elapsed = 0
        self._cached_typing_error_index = None
        self._cached_typing_error_text = None
        correction_physics, fast_navigation_physics = self._setup_physics()
        initial_caps_lock = _is_caps_lock_active() if not self.use_unicode else False
        caps_lock_error = False
        try:
            if self._should_stop(stop_event):
                return
            if not self.use_unicode:
                if initial_caps_lock:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()
                if self.text and initial_caps_lock and self.physics.typing_caps_lock_error_chance > 0 and random.random() < self.physics.typing_caps_lock_error_chance:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()
                    caps_lock_error = True
            index = 0
            while index < len(self.text):
                if not self._wait_if_paused_or_stopped(task, stop_event): break
                if caps_lock_error:
                    index = self._simulate_caps_lock_error(
                        index, timing, correction_physics, fast_navigation_physics
                    )
                    caps_lock_error = False
                    continue
                character = self.text[index]
                if self._cached_typing_error_index == index:
                    incorrect_text = self._cached_typing_error_text
                    self._cached_typing_error_index = None
                    self._cached_typing_error_text = None
                else:
                    incorrect_text = self._get_typing_error_text(character)
                if incorrect_text is not None:
                    index = self._simulate_typing_error(
                        index,
                        character,
                        timing,
                        correction_physics,
                        fast_navigation_physics,
                        incorrect_text,
                        schedule_next_character = True
                    )
                    continue
                next_character = None
                has_next_character = index < len(self.text) - 1
                if has_next_character:
                    next_index = index + 1
                    next_typing_error_text = self._cache_typing_error(next_index)
                    if next_typing_error_text is None: next_character = self.text[next_index]
                    elif next_typing_error_text: next_character = next_typing_error_text[0]
                if has_next_character:
                    self._type_character(
                        character,
                        timing,
                        next_character = next_character,
                        has_next_character = True
                    )
                else: self._type_character(character, timing)
                index += 1
            self._planned_key_press = None
            self._wait_for_key_releases(timing)
        finally:
            try: self._release_active_key_presses()
            finally:
                if not self.use_unicode and _is_caps_lock_active() != initial_caps_lock:
                    _PressKey("caps_lock", physics = self._physical_key_physics).execute()

    def _should_stop(self, stop_event = None):
        task = _ACTIVE_TASK.get()
        if task is not None: return task._is_stop_requested(stop_event)
        return (stop_event is not None and stop_event.is_set()) or KILL_SWITCH_EVENT.is_set()

    def _wait_if_paused_or_stopped(self, task, stop_event = None):
        if task is not None:
            if task._is_stop_requested(stop_event): return False
            if task.is_paused:
                self._planned_key_press = None
                self._release_active_key_presses()
                return task._checkpoint(stop_event)
            return True
        return not ((stop_event is not None and stop_event.is_set()) or KILL_SWITCH_EVENT.is_set())

    def _wait_for_active_interval(self, timing, duration, task):
        if task is None or not isinstance(timing, Timing):
            timing.wait(duration)
            return True
        if not task._wait_with_pause(duration, return_on_pause = True):
            if task.is_paused:
                self._planned_key_press = None
                self._release_active_key_presses()
                return task._checkpoint()
            return False
        return True

    def _wait_and_release_due_keys(self, timing, duration):
        task = _ACTIVE_TASK.get()
        if task is not None and task.is_paused:
            self._planned_key_press = None
            self._release_active_key_presses()
            if not task._checkpoint(): return
        if self._should_stop(): return
        if self._planned_key_press is not None and self._planned_key_press["overlap"] and self._write_elapsed + duration > self._planned_key_press["start_time"]:
            duration = max(0, self._planned_key_press["start_time"] - self._write_elapsed)
        if not self._active_key_presses:
            timing.wait(duration)
            self._write_elapsed += duration
            return
        target_time = self._write_elapsed + duration
        while True:
            self._release_due_key_presses()
            if not self._active_key_presses: break
            if self._should_stop():
                return
            next_release_time = min(key_press["release_time"] for key_press in self._active_key_presses)
            if next_release_time > target_time: break
            wait_duration = next_release_time - self._write_elapsed
            if wait_duration > 0:
                if not self._wait_for_active_interval(timing, wait_duration, task):
                    return
                if not self._active_key_presses: break
                self._write_elapsed = next_release_time
        remaining_duration = target_time - self._write_elapsed
        if remaining_duration > 0 and not self._should_stop():
            if not self._wait_for_active_interval(timing, remaining_duration, task): return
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
            if self._should_stop():
                self._release_active_key_presses()
                return
            next_release_time = min(key_press["release_time"] for key_press in self._active_key_presses)
            self._wait_and_release_due_keys(timing, max(0, next_release_time - self._write_elapsed))

    def _release_active_key_presses(self):
        for key_press in reversed(self._active_key_presses.copy()):
            _send_key(key_press["key"], key_released = True)
            self._active_key_presses.remove(key_press)
            if key_press is self._last_key_press: self._last_key_press = None

    def _press_key(self, key, timing, physics, allow_overlap = True):
        if self._should_stop():
            return
        if self.physics.typing_key_overlap_chance <= 0:
            self._planned_key_press = None
            self._wait_for_key_releases(timing)
            _PressKey(key, physics = physics).execute()
            return
        virtual_key_result = _get_virtual_key_code(key)
        if not virtual_key_result:
            _PressKey(key, physics = physics).execute()
            return
        virtual_key, modifiers = virtual_key_result
        if not allow_overlap or modifiers or (physics.auto_repeat and physics.press_duration > 0.5):
            self._planned_key_press = None
            self._wait_for_key_releases(timing)
            self._last_key_press = None
            _PressKey(key, physics = physics).execute()
            return
        planned_overlap = None
        if self._planned_key_press is not None:
            if self._planned_key_press["virtual_key"] == virtual_key:
                planned_overlap = self._planned_key_press["overlap"]
            self._planned_key_press = None
        press_delay = physics.press_delay
        if physics.press_delay_variation > 0:
            press_delay = _apply_variation(press_delay, physics.press_delay_variation)
        same_key_is_active = any(
            key_press["virtual_key"] == virtual_key for key_press in self._active_key_presses
        )
        if same_key_is_active:
            if planned_overlap is None:
                self._wait_and_release_due_keys(timing, press_delay)
            self._wait_for_key_releases(timing)
            press_delay = 0
        previous_key_press = self._last_key_press
        if previous_key_press not in self._active_key_presses: previous_key_press = None
        if planned_overlap is True: self._release_due_key_presses()
        elif planned_overlap is False: self._wait_for_key_releases(timing)
        elif previous_key_press is not None:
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
                    self._wait_and_release_due_keys(timing, press_delay)
                    self._wait_for_key_releases(timing)
            else:
                self._wait_and_release_due_keys(timing, press_delay)
                self._wait_for_key_releases(timing)
        elif self._active_key_presses:
            self._wait_and_release_due_keys(timing, press_delay)
            self._wait_for_key_releases(timing)
        else: self._wait_and_release_due_keys(timing, press_delay)
        duration = physics.press_duration
        if physics.press_duration_variation > 0:
            duration = _apply_variation(duration, physics.press_duration_variation)
        release_delay = physics.press_delay
        if physics.press_delay_variation > 0:
            release_delay = _apply_variation(release_delay, physics.press_delay_variation)
        if self._should_stop():
            return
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

    def _cache_typing_error(self, index):
        self._cached_typing_error_index = index
        self._cached_typing_error_text = self._get_typing_error_text(self.text[index])
        return self._cached_typing_error_text

    def _get_unicode_typing_error_text(self, correct_character):
        error_chance = self.physics.typing_error_chance
        if error_chance <= 0 or random.random() >= error_chance: return None
        return self._get_incorrect_unicode_character(correct_character)

    def _get_typing_error_text(self, correct_character):
        error_chance = self.physics.typing_error_chance
        modifier_error_chance = self.physics.typing_modifier_error_chance
        if error_chance <= 0 and modifier_error_chance <= 0: return None
        if self.use_unicode: return self._get_unicode_typing_error_text(correct_character)
        layout = _get_active_keyboard_layout()
        action = _get_character_action(correct_character, layout)
        if action is None: return self._get_unicode_typing_error_text(correct_character)
        keyboard_map = _get_keyboard_layout_map(layout)
        if keyboard_map is None: return self._get_unicode_typing_error_text(correct_character)
        virtual_key, modifiers = action
        source_key = _get_key_by_virtual_key(virtual_key, layout)
        if source_key is None: return self._get_unicode_typing_error_text(correct_character)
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
                replacement = keyboard_map._select_neighbor(key.scan_code, keyboard_map.layout_characters)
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

    def _wait_press_delay(
        self,
        timing,
        custom_physics = None,
        next_character = None,
        allow_overlap = True,
        has_next_character = False,
        next_key_is_physical = False
    ):
        physics = custom_physics or self.physics
        if not has_next_character:
            delay = physics.press_delay
            if physics.press_delay_variation > 0:
                delay = _apply_variation(delay, physics.press_delay_variation)
            self._wait_and_release_due_keys(timing, delay)
            return
        action = (
            None
            if self.use_unicode or next_character is None
            else (
                _get_virtual_key_code(next_character)
                if next_key_is_physical else _get_character_action(next_character)
            )
        )
        if action is None:
            self._wait_and_release_due_keys(timing, self._get_press_delay(physics))
            return
        virtual_key, modifiers = action
        previous_key_press = self._last_key_press
        if previous_key_press not in self._active_key_presses: previous_key_press = None
        if previous_key_press is None or modifiers:
            self._wait_and_release_due_keys(timing, self._get_press_delay(physics))
            return
        if virtual_key == previous_key_press["virtual_key"]:
            self._planned_key_press = {"virtual_key": virtual_key, "overlap": False}
            self._wait_and_release_due_keys(timing, self._get_press_delay(physics))
            return
        if not allow_overlap or self.physics.typing_key_overlap_chance <= 0 or random.random() >= self.physics.typing_key_overlap_chance:
            self._planned_key_press = {"virtual_key": virtual_key, "overlap": False}
            self._wait_and_release_due_keys(timing, self._get_press_delay(physics))
            return
        overlap_duration = self.physics.typing_key_overlap_duration
        if self.physics.typing_key_overlap_duration_variation > 0:
            overlap_duration = _apply_variation(
                overlap_duration, self.physics.typing_key_overlap_duration_variation
            )
        target_start_time = previous_key_press["release_time"] - overlap_duration
        if target_start_time <= self._write_elapsed:
            self._planned_key_press = {"virtual_key": virtual_key, "overlap": False}
            self._wait_and_release_due_keys(timing, self._get_press_delay(physics))
            return
        self._planned_key_press = {
            "virtual_key": virtual_key, "overlap": True, "start_time": target_start_time
        }
        self._wait_and_release_due_keys(timing, target_start_time - self._write_elapsed)

    def _get_press_delay(self, physics):
        delay = physics.press_delay
        if physics.press_delay_variation > 0:
            delay = _apply_variation(delay, physics.press_delay_variation)
        return delay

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

    def _type_character(self, character, timing, next_character = None, has_next_character = False):
        self._discard_planned_key_press_if_ineligible(character)
        if self._planned_key_press is None and not self.use_unicode:
            action = _get_character_action(character)
            previous_key_press = self._last_key_press
            if action is not None and not action[1] and previous_key_press is not None and previous_key_press in self._active_key_presses and action[0] != previous_key_press["virtual_key"] and self.physics.typing_key_overlap_chance > 0:
                self._wait_press_delay(
                    timing,
                    custom_physics = self._physical_key_physics,
                    next_character = character,
                    has_next_character = True
                )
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
        if has_next_character:
            next_action = (
                None
                if self.use_unicode or next_character is None
                else _get_character_action(next_character)
            )
            previous_key_press = self._last_key_press
            if previous_key_press not in self._active_key_presses: previous_key_press = None
            overlap_can_be_planned = (
                next_action is not None
                and not next_action[1]
                and previous_key_press is not None
                and next_action[0] != previous_key_press["virtual_key"]
                and self.physics.typing_key_overlap_chance > 0
            )
            if overlap_can_be_planned:
                self._wait_press_delay(timing, next_character = next_character, has_next_character = True)
        self._wait_special_character_delay(character, timing)
        if has_next_character and not overlap_can_be_planned: self._wait_press_delay(timing)

    def _discard_planned_key_press_if_ineligible(self, character):
        if self._planned_key_press is None: return
        action = None if self.use_unicode else _get_character_action(character)
        if action is None or action[1] or action[0] != self._planned_key_press["virtual_key"]:
            self._planned_key_press = None

    def _type_extra_characters(self, current_index, timing):
        extra_characters_typed = 0
        while current_index + 1 + extra_characters_typed < len(self.text):
            if self._should_stop():
                break
            if random.random() < self.physics.typing_error_delayed_realization_chance:
                next_character = self.text[current_index + 1 + extra_characters_typed]
                self._wait_press_delay(timing, next_character = next_character, has_next_character = True)
                self._type_character(next_character, timing)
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
            next_character = self.text[current_index + 1 + j]
            self._wait_press_delay(timing, next_character = next_character, has_next_character = True)
            self._type_character(next_character, timing)

    def _correct_with_arrows(
        self,
        correct_character,
        extra_characters_typed,
        timing,
        correction_physics,
        fast_navigation_physics,
        incorrect_character_count = 1
    ):
        self._wait_press_delay(
            timing,
            custom_physics = correction_physics,
            next_character = "left_arrow",
            has_next_character = True,
            next_key_is_physical = True
        )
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
        incorrect_text,
        schedule_next_character = True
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
        next_index = index + extra_characters_typed + 1
        if schedule_next_character and next_index < len(self.text):
            next_typing_error_text = self._cache_typing_error(next_index)
            next_character = (
                self.text[next_index]
                if next_typing_error_text is None
                else next_typing_error_text[0] if next_typing_error_text else None
            )
            self._wait_press_delay(
                timing,
                custom_physics = correction_physics,
                next_character = next_character,
                has_next_character = True
            )
        else:
            after_correction_delay = self.physics.typing_error_correction_delay
            if self.physics.typing_error_correction_delay_variation > 0:
                after_correction_delay = _apply_variation(
                    after_correction_delay, self.physics.typing_error_correction_delay_variation
                )
            self._wait_and_release_due_keys(timing, after_correction_delay)
        return next_index

    def _simulate_caps_lock_error(self, index, timing, correction_physics, fast_navigation_physics):
        error_start_index = index
        while index < len(self.text):
            if self._should_stop():
                break
            character = self.text[index]
            if self._cached_typing_error_index == index:
                incorrect_text = self._cached_typing_error_text
                self._cached_typing_error_index = None
                self._cached_typing_error_text = None
            else: incorrect_text = self._get_typing_error_text(character)
            if incorrect_text is not None:
                index = self._simulate_typing_error(
                    index,
                    character,
                    timing,
                    correction_physics,
                    fast_navigation_physics,
                    incorrect_text,
                    schedule_next_character = False
                )
            else:
                self._type_character(character, timing)
                index += 1
            if index < len(self.text):
                if random.random() >= self.physics.typing_error_delayed_realization_chance: break
                next_typing_error_text = self._cache_typing_error(index)
                next_character = (
                    self.text[index]
                    if next_typing_error_text is None
                    else next_typing_error_text[0] if next_typing_error_text else None
                )
                self._wait_press_delay(timing, next_character = next_character, has_next_character = True)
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