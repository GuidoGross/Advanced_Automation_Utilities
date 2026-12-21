from .._utilities import _validate_between_range
from dataclasses import dataclass

@dataclass(frozen = True)
class KeyboardPhysics:
    """
    **`KeyboardPhysics`:** Configures keyboard timing and typing behavior.

    **Description:**

    Configuration class that defines the timing characteristics for keyboard actions, allowing for human-like typing speeds or instantaneous execution.

    **Arguments:**

    - **`press_delay` (`float`):** Seconds. Must be ≥ 0.
    - **`press_delay_variation` (`float`):** Must be ≥ 0.
    - **`press_duration` (`float`):** Seconds. Must be ≥ 0.
    - **`press_duration_variation` (`float`):** Must be ≥ 0.
    - **`hotkey_delay` (`float`):** Seconds. Must be ≥ 0.
    - **`hotkey_delay_variation` (`float`):** Must be ≥ 0.
    - **`typing_special_character_delay` (`float`):** Seconds. Must be ≥ 0.
    - **`typing_special_character_delay_variation` (`float`):** Must be ≥ 0.
    - **`typing_key_overlap_chance` (`float`):** Must be ≥ 0 and ≤ 1.
    - **`typing_key_overlap_duration` (`float`):** Seconds. Must be ≥ 0 and ≤ the minimum press duration minus the minimum press interval (including variation).
    - **`typing_key_overlap_duration_variation` (`float`):** Must be ≥ 0.
    - **`typing_error_chance` (`float`):** Must be ≥ 0 and ≤ 1.
    - **`typing_modifier_error_chance` (`float`):** Must be ≥ 0 and ≤ 1.
    - **`typing_caps_lock_error_chance` (`float`):** Must be ≥ 0 and ≤ 1.
    - **`typing_error_correction_delay` (`float`):** Seconds. Must be ≥ 0.
    - **`typing_error_correction_delay_variation` (`float`):** Must be ≥ 0.
    - **`typing_error_delayed_realization_chance` (`float`):** Must be ≥ 0 and ≤ 1.
    - **`auto_repeat` (`bool`)**

    **Example:**

    ```python
    keyboard_physics = KeyboardPhysics(
        press_delay = 0.1,
        press_delay_variation = 0.5,
        press_duration = 0.1,
        press_duration_variation = 0.1,
        hotkey_delay = 0.1,
        hotkey_delay_variation = 0.5,
        typing_special_character_delay = 0.1,
        typing_special_character_delay_variation = 0.5,
        typing_key_overlap_chance = 0.25,
        typing_key_overlap_duration = 0.025,
        typing_key_overlap_duration_variation = 0.1,
        typing_error_chance = 0.025,
        typing_modifier_error_chance = 0.025,
        typing_caps_lock_error_chance = 0.5,
        typing_error_correction_delay = 0.25,
        typing_error_correction_delay_variation = 0.5,
        typing_error_delayed_realization_chance = 0.5,
        auto_repeat = True
    )
    keyboard = Keyboard(physics = keyboard_physics)
    ```
    """
    press_delay: float = 0.025
    press_delay_variation: float = 0
    press_duration: float = 0.025
    press_duration_variation: float = 0
    hotkey_delay: float = 0
    hotkey_delay_variation: float = 0
    typing_special_character_delay: float = 0
    typing_special_character_delay_variation: float = 0
    typing_key_overlap_chance: float = 0
    typing_key_overlap_duration: float = 0
    typing_key_overlap_duration_variation: float = 0
    typing_error_chance: float = 0
    typing_modifier_error_chance: float = 0
    typing_caps_lock_error_chance: float = 0
    typing_error_correction_delay: float = 0.025
    typing_error_correction_delay_variation: float = 0
    typing_error_delayed_realization_chance: float = 0
    auto_repeat: bool = True

    def __post_init__(self) -> None:
        """
        **Description:**

        Validates the field values after the instance is created. Raises a `ValueError` if a chance is not between 0 and 1, if any other numeric field is negative, or if typing key overlaps are enabled and the maximum overlap duration is zero or longer than the minimum press duration minus the minimum press interval.

        **Returns:**

        **`None`**
        """
        _validate_between_range(
            press_delay = self.press_delay,
            press_delay_variation = self.press_delay_variation,
            press_duration = self.press_duration,
            press_duration_variation = self.press_duration_variation,
            hotkey_delay = self.hotkey_delay,
            hotkey_delay_variation = self.hotkey_delay_variation,
            typing_special_character_delay = self.typing_special_character_delay,
            typing_special_character_delay_variation = self.typing_special_character_delay_variation,
            typing_key_overlap_duration = self.typing_key_overlap_duration,
            typing_key_overlap_duration_variation = self.typing_key_overlap_duration_variation,
            typing_error_correction_delay = self.typing_error_correction_delay,
            typing_error_correction_delay_variation = self.typing_error_correction_delay_variation
        )
        _validate_between_range(
            0,
            1,
            typing_key_overlap_chance = self.typing_key_overlap_chance,
            typing_error_chance = self.typing_error_chance,
            typing_modifier_error_chance = self.typing_modifier_error_chance,
            typing_caps_lock_error_chance = self.typing_caps_lock_error_chance,
            typing_error_delayed_realization_chance = self.typing_error_delayed_realization_chance
        )
        if self.typing_key_overlap_chance > 0:
            maximum_overlap_duration = (
                self.typing_key_overlap_duration * (1 + self.typing_key_overlap_duration_variation)
            )
            minimum_press_duration = max(0, self.press_duration * (1 - self.press_duration_variation))
            minimum_press_interval = max(0, self.press_delay * (1 - self.press_delay_variation))
            maximum_available_overlap = max(0, minimum_press_duration - minimum_press_interval)
            if maximum_overlap_duration <= 0 or maximum_overlap_duration > maximum_available_overlap:
                raise ValueError(
                    "The maximum typing key overlap duration must be greater than zero and no greater than the minimum press duration minus the minimum press interval."
                )