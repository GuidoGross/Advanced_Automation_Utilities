from .controller import Controller
from .task import Task
from typing import Literal, Union

MouseButton = Literal["left", "right", "middle"]
"""
**`MouseButton`:** Identifies a mouse button.

**Description:**

Use `"left"`, `"right"`, or `"middle"` with click actions. Matching is case-insensitive.
"""

KeyName = Literal[
    "shift", "left_shift", "right_shift", "ctrl", "left_ctrl", "right_ctrl", "alt", "left_alt",
    "right_alt", "windows", "left_windows", "right_windows",
    "enter", "tab", "space", "backspace", "insert", "delete", "clear",
    "left_arrow", "up_arrow", "right_arrow", "down_arrow", "home", "end", "page_up", "page_down",
    "caps_lock", "num_lock", "scroll_lock",
    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
    "numpad_0", "numpad_1", "numpad_2", "numpad_3", "numpad_4", "numpad_5", "numpad_6", "numpad_7",
    "numpad_8", "numpad_9", "numpad_enter", "numpad_decimal", "numpad_equal", "decimal_key",
    "separator_key", "add_key", "subtract_key", "multiply_key", "divide_key",
    "comma", "period", "semicolon", "apostrophe", "slash", "backslash", "iso_backslash", "left_bracket",
    "right_bracket", "backtick", "minus", "equals",
    "esc", "menu", "application", "print_screen", "pause", "sleep", "help", "select", "print", "execute",
    "zoom",
    "volume_mute", "volume_down", "volume_up", "media_play_pause", "media_stop", "media_previous",
    "media_next",
    "browser_back", "browser_forward", "browser_refresh", "browser_stop", "browser_search",
    "browser_favorites", "browser_home"
]
"""
**`KeyName`:** Identifies a key by its name.

**Description:**

Named keys accepted by `Keyboard` and `KillSwitch`. Single characters that the active keyboard layout can produce, such as `"a"` or `"1"`, are also accepted. Matching is case-insensitive.

- **Modifiers:** `"shift"`, `"left_shift"`, `"right_shift"`, `"ctrl"`, `"left_ctrl"`, `"right_ctrl"`, `"alt"`, `"left_alt"`, `"right_alt"`, `"windows"`, `"left_windows"`, `"right_windows"`.
- **Editing and whitespace:** `"enter"`, `"tab"`, `"space"`, `"backspace"`, `"insert"`, `"delete"`, `"clear"`.
- **Navigation:** `"left_arrow"`, `"up_arrow"`, `"right_arrow"`, `"down_arrow"`, `"home"`, `"end"`, `"page_up"`, `"page_down"`.
- **Locks:** `"caps_lock"`, `"num_lock"`, `"scroll_lock"`.
- **Function keys:** `"f1"`, `"f2"`, `"f3"`, `"f4"`, `"f5"`, `"f6"`, `"f7"`, `"f8"`, `"f9"`, `"f10"`, `"f11"`, `"f12"`.
- **Numeric keypad:** `"numpad_0"`, `"numpad_1"`, `"numpad_2"`, `"numpad_3"`, `"numpad_4"`, `"numpad_5"`, `"numpad_6"`, `"numpad_7"`, `"numpad_8"`, `"numpad_9"`, `"numpad_enter"`, `"numpad_decimal"`, `"numpad_equal"`, `"decimal_key"`, `"separator_key"`, `"add_key"`, `"subtract_key"`, `"multiply_key"`, `"divide_key"`.
- **Punctuation:** `"comma"`, `"period"`, `"semicolon"`, `"apostrophe"`, `"slash"`, `"backslash"`, `"iso_backslash"`, `"left_bracket"`, `"right_bracket"`, `"backtick"`, `"minus"`, `"equals"`.
- **System:** `"esc"`, `"menu"`, `"application"`, `"print_screen"`, `"pause"`, `"sleep"`, `"help"`, `"select"`, `"print"`, `"execute"`, `"zoom"`.
- **Media and volume:** `"volume_mute"`, `"volume_down"`, `"volume_up"`, `"media_play_pause"`, `"media_stop"`, `"media_previous"`, `"media_next"`.
- **Browser:** `"browser_back"`, `"browser_forward"`, `"browser_refresh"`, `"browser_stop"`, `"browser_search"`, `"browser_favorites"`, `"browser_home"`.
"""

ScrollDirection = Literal["up", "down", "left", "right"]
"""
**`ScrollDirection`:** Specifies a scrolling direction.

**Description:**

Use `"up"`, `"down"`, `"left"`, or `"right"` with mouse scroll actions. Matching is case-insensitive.
"""

ColorFormat = Literal["rgb", "hexadecimal"]
"""
**`ColorFormat`:** Specifies the format of a pixel color.

**Description:**

Returns an RGB tuple for `"rgb"` or a hexadecimal string for `"hexadecimal"`. Matching is case-insensitive.
"""

PixelColor = Union[tuple[int, int, int], str]
"""
**`PixelColor`:** Represents a pixel color.

**Description:**

An RGB tuple of three integers or a hexadecimal string used to represent or match a pixel color.
"""

SystemSound = Literal["info", "warning", "error", "question", "ok"]
"""
**`SystemSound`:** Identifies a system sound.

**Description:**

Values accepted by `Sound.play_system_sound()`. Matching is case-insensitive.
"""

ProcessPriority = Literal["idle", "below_normal", "normal", "above_normal", "high", "realtime"]
"""
**`ProcessPriority`:** Identifies a Windows process priority class.

**Description:**

Values accepted by `Process.set_priority()` and returned by `Process.priority()`, from lowest to highest: `"idle"`, `"below_normal"`, `"normal"`, `"above_normal"`, `"high"`, `"realtime"`. Matching is case-insensitive.
"""

IntervalMode = Literal["from_start", "after_completion"]
"""
**`IntervalMode`:** Controls when each recurring interval starts.

**Description:**

`"from_start"` measures from each callback's start; `"after_completion"` measures from its finish. Matching is case-insensitive.
"""

__all__ = [
    "Controller",
    "Task",
    "MouseButton",
    "KeyName",
    "ScrollDirection",
    "ColorFormat",
    "PixelColor",
    "SystemSound",
    "ProcessPriority",
    "IntervalMode"
]