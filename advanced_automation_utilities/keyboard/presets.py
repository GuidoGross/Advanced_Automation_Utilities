from .keyboard_physics import KeyboardPhysics
from typing import Final

KEYBOARD_SLOW: Final[KeyboardPhysics] = KeyboardPhysics(
    press_delay = 0.25,
    press_delay_variation = 0.5,
    press_duration = 0.25,
    press_duration_variation = 0.1,
    hotkey_delay = 0.25,
    hotkey_delay_variation = 0.5,
    typing_special_character_delay = 0.25,
    typing_special_character_delay_variation = 0.5,
    typing_key_overlap_chance = 0,
    typing_key_overlap_duration = 0,
    typing_key_overlap_duration_variation = 0,
    typing_error_chance = 0.125,
    typing_modifier_error_chance = 0.125,
    typing_caps_lock_error_chance = 0.25,
    typing_error_correction_delay = 0.5,
    typing_error_correction_delay_variation = 0.5,
    typing_error_delayed_realization_chance = 0.25,
    auto_repeat = True
)
"""
**`KEYBOARD_SLOW`:** Slower keyboard input with longer delays.

**Description:**

This profile lengthens keypress, hotkey, and special-character delays, as well as error-correction timing, for a more deliberate typing pace.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_SLOW)
```
"""

KEYBOARD_NORMAL: Final[KeyboardPhysics] = KeyboardPhysics(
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
"""
**`KEYBOARD_NORMAL`:** Balanced keyboard timing for general-purpose typing.

**Description:**

This profile uses intermediate keypress, hotkey, and special-character delays while retaining the configured typing variations and error-correction behavior.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_NORMAL)
```
"""

KEYBOARD_FAST: Final[KeyboardPhysics] = KeyboardPhysics(
    press_delay = 0.05,
    press_delay_variation = 0.5,
    press_duration = 0.05,
    press_duration_variation = 0.1,
    hotkey_delay = 0.05,
    hotkey_delay_variation = 0.5,
    typing_special_character_delay = 0.05,
    typing_special_character_delay_variation = 0.5,
    typing_key_overlap_chance = 0.5,
    typing_key_overlap_duration = 0.0125,
    typing_key_overlap_duration_variation = 0.1,
    typing_error_chance = 0.05,
    typing_modifier_error_chance = 0.05,
    typing_caps_lock_error_chance = 0.75,
    typing_error_correction_delay = 0.125,
    typing_error_correction_delay_variation = 0.5,
    typing_error_delayed_realization_chance = 0.75,
    auto_repeat = True
)
"""
**`KEYBOARD_FAST`:** Faster keyboard input with shorter delays.

**Description:**

This profile shortens keypress, hotkey, special-character, and error-correction delays for a faster pace while preserving timing variation and the preset's typing-error settings.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_FAST)
```
"""