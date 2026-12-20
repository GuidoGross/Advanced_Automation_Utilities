from ._mouse_action import _MouseAction
from ._move import _Move
from .._utilities import (
    _validate_region, _validate_between_range, _apply_variation, _MINIMUM_POSITIVE_VALUE
)
from ..screen import Screen
from ..task import _get_active_time, _should_stop
from ..timing._wait import _Wait
from ..backend.windows.mouse._cursor import _get_cursor_position
import math
import random

class _Wander(_MouseAction):
    _DEFAULT_REGION_TOP_MARGIN_RATIO = 0.1
    _CANDIDATES_PER_STEP = 8
    _GAUSSIAN_SIGMA_DIVISOR = 3

    def __init__(self, duration, region = None, maximum_steps = None, physics = None):
        super().__init__(physics = physics)
        self.duration = duration
        self.region = region
        self.maximum_steps = maximum_steps
        _validate_region(self.region)
        _validate_between_range(duration = self.duration, maximum_steps = self.maximum_steps)

    def execute(self, stop_event = None):
        if self.duration == 0: return
        start_time = _get_active_time()
        if self.region is None: self.region = self._get_default_region()
        left, top, right, bottom = self.region
        region_diagonal = math.hypot(right - left, bottom - top)
        steps_taken = 0
        while not _should_stop(stop_event):
            remaining = self.duration - (_get_active_time() - start_time)
            if remaining <= 0 or steps_taken == self.maximum_steps: return
            distance = region_diagonal * _apply_variation(
                self.physics.wander_distance_ratio, self.physics.wander_distance_ratio_variation
            )
            move_duration = self._estimate_move_duration(distance)
            delay = self._calculate_delay(remaining, steps_taken, move_duration)
            if move_duration + delay > remaining:
                _Wait(remaining).execute(stop_event = stop_event)
                return
            target_x, target_y = self._get_next_target(distance)
            _Move(target_x, target_y, self.physics).execute(stop_event = stop_event)
            steps_taken += 1
            _Wait(delay).execute(stop_event = stop_event)

    def _get_default_region(self):
        left, top, right, bottom = Screen().work_area
        return left, top + int((bottom - top) * self._DEFAULT_REGION_TOP_MARGIN_RATIO), right, bottom

    def _estimate_move_duration(self, distance):
        if self.physics.duration > 0: return self.physics.duration * (1 + self.physics.duration_variation)
        if self.physics.speed == 0: return 0
        minimum_speed = max(
            _MINIMUM_POSITIVE_VALUE, self.physics.speed * (1 - self.physics.speed_variation)
        )
        maximum_base_duration = (
            self.physics.base_duration * (1 + self.physics.base_duration_variation)
        )
        return maximum_base_duration + distance / minimum_speed

    def _calculate_delay(self, remaining, steps_taken, move_duration):
        if self.maximum_steps is None or math.isinf(remaining):
            return _apply_variation(self.physics.wander_delay, self.physics.wander_delay_variation)
        return max(0, remaining / (self.maximum_steps - steps_taken) - move_duration)

    def _get_next_target(self, distance):
        current_x, current_y = _get_cursor_position()
        left, top, right, bottom = self.region
        center_x = (left + right) / 2
        center_y = (top + bottom) / 2
        maximum_distance = math.hypot((right - left) / 2, (bottom - top) / 2)
        padding_x = min(distance * self.physics.inconsistency, (right - left) / 2)
        padding_y = min(distance * self.physics.inconsistency, (bottom - top) / 2)
        choices = []
        weights = []
        for _ in range(self._CANDIDATES_PER_STEP):
            angle = random.uniform(0, 2 * math.pi)
            candidate_x = current_x + distance * math.cos(angle)
            candidate_y = current_y + distance * math.sin(angle)
            candidate_x = max(left + padding_x, min(right - 1 - padding_x, candidate_x))
            candidate_y = max(top + padding_y, min(bottom - 1 - padding_y, candidate_y))
            distance_to_center = math.hypot(candidate_x - center_x, candidate_y - center_y)
            sigma = maximum_distance / self._GAUSSIAN_SIGMA_DIVISOR
            choices.append((candidate_x, candidate_y))
            weights.append(math.exp(-0.5 * (distance_to_center / sigma) ** 2))
        return random.choices(choices, weights = weights)[0]