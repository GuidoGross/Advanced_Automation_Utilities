from .mouse_physics import MousePhysics
from typing import Final

MOUSE_SLOW: Final[MousePhysics] = MousePhysics(
    speed = 625,
    speed_variation = 0.1,
    base_duration = 0.1,
    base_duration_variation = 0.1,
    inconsistency = 0.1,
    target_radius = 5,
    readjustment_duration_ratio = 0.25,
    click_delay = 0.05,
    click_delay_variation = 0.1,
    click_duration = 0.05,
    click_duration_variation = 0.1,
    scroll_speed = 500,
    scroll_speed_variation = 0.1,
    scroll_step = 120,
    scroll_pause_variation = 0.1,
    wander_delay = 5,
    wander_delay_variation = 0.1,
    wander_distance_ratio = 0.125,
    wander_distance_ratio_variation = 0.1
)
"""
**`MOUSE_SLOW`:** Slower, more deliberate mouse interactions.

**Description:**

This profile reduces cursor and scrolling speeds and lengthens the intervals between wandering movements. Click timings remain similar to the normal preset.

**Example:**

```python
mouse = Mouse(physics = MOUSE_SLOW)
```
"""

MOUSE_NORMAL: Final[MousePhysics] = MousePhysics(
    speed = 1_250,
    speed_variation = 0.1,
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
    scroll_step = 120,
    scroll_pause_variation = 0.1,
    wander_delay = 2.5,
    wander_delay_variation = 0.1,
    wander_distance_ratio = 0.25,
    wander_distance_ratio_variation = 0.1
)
"""
**`MOUSE_NORMAL`:** Balanced mouse timing for general-purpose interactions.

**Description:**

This profile uses moderate cursor and scrolling speeds, along with intermediate wandering intervals and standard click timings.

**Example:**

```python
mouse = Mouse(physics = MOUSE_NORMAL)
```
"""

MOUSE_FAST: Final[MousePhysics] = MousePhysics(
    speed = 2_500,
    speed_variation = 0.1,
    base_duration = 0.1,
    base_duration_variation = 0.1,
    inconsistency = 0.25,
    target_radius = 25,
    readjustment_duration_ratio = 0.25,
    click_delay = 0.025,
    click_delay_variation = 0.1,
    click_duration = 0.025,
    click_duration_variation = 0.1,
    scroll_speed = 2_000,
    scroll_speed_variation = 0.1,
    scroll_step = 120,
    scroll_pause_variation = 0.1,
    wander_delay = 1.25,
    wander_delay_variation = 0.1,
    wander_distance_ratio = 0.5,
    wander_distance_ratio_variation = 0.1
)
"""
**`MOUSE_FAST`:** Faster mouse interactions with shorter pauses.

**Description:**

This profile makes cursor movement and scrolling faster, with quicker clicks and shorter pauses between wandering movements.

**Example:**

```python
mouse = Mouse(physics = MOUSE_FAST)
```
"""