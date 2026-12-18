**[Home](Home)** ➔ **[Physics](Physics)**

<div align = "center">

# **Physics**

**To evade bot-detection mechanisms and simulate real user interactions, both `Mouse` and `Keyboard` modules are governed by highly configurable, immutable dataclasses (`MousePhysics` and `KeyboardPhysics`) that force pointer movements to follow randomized Bézier curves with dynamic speeds and overshoots, while making keyboard typing simulate human delays, keystroke variations, and even random typos with delayed corrections.**

</div>

---

## **MousePhysics**

Configures movement, clicking, scrolling, and wandering behavior.

**Description:**

Configuration class that defines the timing and movement characteristics for mouse actions, allowing for human-like or instantaneous execution.

**Arguments:**

- **`speed` (`float`):** Must be ≥ 0.
- **`minimum_speed` (`float`):** Must be ≥ 0.
- **`maximum_speed` (`float`):** Must be ≥ 0.
- **`speed_variation` (`float`):** Must be ≥ 0.
- **`duration` (`float`):** Seconds. Must be ≥ 0.
- **`duration_variation` (`float`):** Must be ≥ 0.
- **`base_duration` (`float`):** Seconds. Must be ≥ 0.
- **`base_duration_variation` (`float`):** Must be ≥ 0.
- **`inconsistency` (`float`):** Must be ≥ 0.
- **`target_radius` (`float`):** Must be ≥ 0.
- **`readjustment_duration_ratio` (`float`):** Must be ≥ 0 and ≤ 1.
- **`click_delay` (`float`):** Seconds. Must be ≥ 0.
- **`click_delay_variation` (`float`):** Must be ≥ 0.
- **`click_duration` (`float`):** Seconds. Must be ≥ 0.
- **`click_duration_variation` (`float`):** Must be ≥ 0.
- **`scroll_speed` (`float`):** Must be ≥ 0.
- **`scroll_speed_variation` (`float`):** Must be ≥ 0.
- **`scroll_duration` (`float`):** Seconds. Must be ≥ 0.
- **`scroll_duration_variation` (`float`):** Must be ≥ 0.
- **`scroll_step` (`int`):** Must be ≥ 1.
- **`scroll_pause_variation` (`float`):** Must be ≥ 0.
- **`wander_delay` (`float`):** Seconds. Must be ≥ 0.
- **`wander_delay_variation` (`float`):** Must be ≥ 0.
- **`wander_distance_ratio` (`float`):** Must be ≥ 0.
- **`wander_distance_ratio_variation` (`float`):** Must be ≥ 0.

**Example:**

```python
mouse_physics = MousePhysics(
    speed = 1_250,
    minimum_speed = 0,
    maximum_speed = 0,
    speed_variation = 0.1,
    duration = 0,
    duration_variation = 0,
    base_duration = 0.1,
    base_duration_variation = 0.1,
    inconsistency = 0.25,
    target_radius = 10,
    readjustment_duration_ratio = 0.25,
    click_delay = 0.05,
    click_delay_variation = 0.1,
    click_duration = 0.05,
    click_duration_variation = 0.1,
    scroll_speed = 1_000,
    scroll_speed_variation = 0.1,
    scroll_duration = 0,
    scroll_duration_variation = 0,
    scroll_step = 120,
    scroll_pause_variation = 0.1,
    wander_delay = 2.5,
    wander_delay_variation = 0.1,
    wander_distance_ratio = 0.25,
    wander_distance_ratio_variation = 0.1
)
mouse = Mouse(physics = mouse_physics)
```

---

## **KeyboardPhysics**

Configures keyboard timing and typing behavior.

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

---

## **Mouse presets**

### **`MOUSE_SLOW`**

Slower, more deliberate mouse interactions.

**Description:**

This profile reduces cursor and scrolling speeds and lengthens the intervals between wandering movements. Click timings remain similar to the normal preset.

**Example:**

```python
mouse = Mouse(physics = MOUSE_SLOW)
```

### **`MOUSE_NORMAL`**

Balanced mouse timing for general-purpose interactions.

**Description:**

This profile uses moderate cursor and scrolling speeds, along with intermediate wandering intervals and standard click timings.

**Example:**

```python
mouse = Mouse(physics = MOUSE_NORMAL)
```

### **`MOUSE_FAST`**

Faster mouse interactions with shorter pauses.

**Description:**

This profile makes cursor movement and scrolling faster, with quicker clicks and shorter pauses between wandering movements.

**Example:**

```python
mouse = Mouse(physics = MOUSE_FAST)
```

---

## **Keyboard presets**

### **`KEYBOARD_SLOW`**

Slower keyboard input with longer delays.

**Description:**

This profile lengthens keypress, hotkey, and special-character delays, as well as error-correction timing, for a more deliberate typing pace.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_SLOW)
```

### **`KEYBOARD_NORMAL`**

Balanced keyboard timing for general-purpose typing.

**Description:**

This profile uses intermediate keypress, hotkey, and special-character delays while retaining the configured typing variations and error-correction behavior.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_NORMAL)
```

### **`KEYBOARD_FAST`**

Faster keyboard input with shorter delays.

**Description:**

This profile shortens keypress, hotkey, special-character, and error-correction delays for a faster pace while preserving timing variation and the preset's typing-error settings.

**Example:**

```python
keyboard = Keyboard(physics = KEYBOARD_FAST)
```