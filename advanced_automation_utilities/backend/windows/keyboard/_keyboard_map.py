from dataclasses import dataclass
import math
import random

@dataclass(frozen = True)
class _PhysicalKey:
    name: str
    scan_code: int
    rectangles: tuple
    cluster: str
    produces_characters: bool = True

class _KeyboardMap:
    def __init__(self, keys, layout_characters = None):
        self.keys = tuple(keys)
        self.layout_characters = dict(layout_characters or {})
        self._keys_by_scan_code = {key.scan_code: key for key in self.keys}

    def _get_key_by_scan_code(self, scan_code):
        return self._keys_by_scan_code.get(scan_code)

    def _get_neighboring_keys(self, scan_code, maximum_distance = 0.25):
        source_key = self._get_key_by_scan_code(scan_code)
        if source_key is None:
            return ()
        neighbors = []
        for key in self.keys:
            if key is source_key or key.cluster != source_key.cluster: continue
            if not key.produces_characters: continue
            distance = _calculate_minimum_key_distance(source_key, key)
            if distance <= maximum_distance: neighbors.append((key, distance))
        return tuple(neighbors)

    def _select_neighbor(self, scan_code, layout_characters = None, maximum_distance = 3):
        source_key = self._get_key_by_scan_code(scan_code)
        if source_key is None: return None
        characters = layout_characters or self.layout_characters
        candidates = []
        for key in self.keys:
            if key is source_key or key.cluster != source_key.cluster: continue
            if not key.produces_characters: continue
            distance = _calculate_minimum_key_distance(source_key, key)
            if distance >= maximum_distance: continue
            state = characters.get(key.scan_code)
            if state is None or len(state) != 2: continue
            candidates.append((key, state, distance))
        if not candidates: return None
        sigma = 1 / math.sqrt(-2 * math.log(0.05))
        weights = [
            math.exp(-(distance * distance) / (2 * sigma * sigma)) for _, _, distance in candidates
        ]
        return random.choices(candidates, weights = weights, k = 1)[0][0]

    def _get_characters_by_scan_code(self, scan_code):
        return self.layout_characters.get(scan_code)

def _calculate_rectangle_distance(first, second):
    first_left, first_top, first_width, first_height = first
    second_left, second_top, second_width, second_height = second
    first_right = first_left + first_width
    first_bottom = first_top + first_height
    second_right = second_left + second_width
    second_bottom = second_top + second_height
    horizontal_distance = max(second_left - first_right, first_left - second_right, 0)
    vertical_distance = max(second_top - first_bottom, first_top - second_bottom, 0)
    return math.hypot(horizontal_distance, vertical_distance)

def _calculate_minimum_key_distance(first, second):
    return min(
        _calculate_rectangle_distance(first_rectangle, second_rectangle)
        for first_rectangle in first.rectangles
        for second_rectangle in second.rectangles
    )

def _create_main_keys():
    keys = [
        _PhysicalKey("esc", 1, ((0, 2, 1, 1),), "function", False),
        _PhysicalKey("tab", 15, ((0, 4, 1.5, 1),), "main", False),
        _PhysicalKey("caps_lock", 58, ((0, 3, 1.75, 1),), "main", False),
        _PhysicalKey("left_shift", 42, ((0, 1, 2.25, 1),), "main", False),
        _PhysicalKey("right_shift", 54, ((12.25, 1, 2.75, 1),), "main", False),
        _PhysicalKey("left_ctrl", 29, ((0, 0, 1.25, 1),), "main", False),
        _PhysicalKey("left_windows", 91, ((1.25, 0, 1.25, 1),), "main", False),
        _PhysicalKey("left_alt", 56, ((2.5, 0, 1.25, 1),), "main", False),
        _PhysicalKey("space", 57, ((3.75, 0, 6.25, 1),), "main"),
        _PhysicalKey("right_alt", 364, ((10, 0, 1.25, 1),), "main", False),
        _PhysicalKey("right_windows", 92, ((11.25, 0, 1.25, 1),), "main", False),
        _PhysicalKey("application", 93, ((12.5, 0, 1.25, 1),), "main", False),
        _PhysicalKey("right_ctrl", 285, ((13.75, 0, 1.25, 1),), "main", False)
    ]
    number_row = (
        (41, "backtick", 0),
        (2, "1", 1),
        (3, "2", 2),
        (4, "3", 3),
        (5, "4", 4),
        (6, "5", 5),
        (7, "6", 6),
        (8, "7", 7),
        (9, "8", 8),
        (10, "9", 9),
        (11, "0", 10),
        (12, "minus", 11),
        (13, "equals", 12),
        (14, "backspace", 13)
    )
    for scan_code, name, column in number_row:
        width = 2 if name == "backspace" else 1
        keys.append(_PhysicalKey(name, scan_code, ((column, 5, width, 1),), "main"))
    qwerty_row = (
        (16, "q", 1.5),
        (17, "w", 2.5),
        (18, "e", 3.5),
        (19, "r", 4.5),
        (20, "t", 5.5),
        (21, "y", 6.5),
        (22, "u", 7.5),
        (23, "i", 8.5),
        (24, "o", 9.5),
        (25, "p", 10.5),
        (26, "left_bracket", 11.5),
        (27, "right_bracket", 12.5)
    )
    for scan_code, name, column in qwerty_row:
        keys.append(_PhysicalKey(name, scan_code, ((column, 4, 1, 1),), "main"))
    keys.append(_PhysicalKey("backslash", 43, ((13.5, 4, 1.5, 1),), "main"))
    home_row = (
        (30, "a", 1.75),
        (31, "s", 2.75),
        (32, "d", 3.75),
        (33, "f", 4.75),
        (34, "g", 5.75),
        (35, "h", 6.75),
        (36, "j", 7.75),
        (37, "k", 8.75),
        (38, "l", 9.75),
        (39, "semicolon", 10.75),
        (40, "apostrophe", 11.75)
    )
    for scan_code, name, column in home_row:
        keys.append(_PhysicalKey(name, scan_code, ((column, 3, 1, 1),), "main"))
    keys.append(_PhysicalKey("enter", 28, ((12.75, 3, 2.25, 1),), "main", False))
    bottom_row = (
        (44, "z", 2.25),
        (45, "x", 3.25),
        (46, "c", 4.25),
        (47, "v", 5.25),
        (48, "b", 6.25),
        (49, "n", 7.25),
        (50, "m", 8.25),
        (51, "comma", 9.25),
        (52, "period", 10.25),
        (53, "slash", 11.25)
    )
    for scan_code, name, column in bottom_row:
        keys.append(_PhysicalKey(name, scan_code, ((column, 2, 1, 1),), "main"))
    return keys

def _create_iso_enter():
    return _PhysicalKey("enter", 28, ((13.5, 4, 1.5, 1), (13.75, 3, 1.25, 1)), "main", False)

def _create_navigation_keys():
    return [
        _PhysicalKey("insert", 338, ((15, 0, 1, 1),), "navigation", False),
        _PhysicalKey("home", 327, ((16, 0, 1, 1),), "navigation", False),
        _PhysicalKey("page_up", 329, ((17, 0, 1, 1),), "navigation", False),
        _PhysicalKey("delete", 339, ((15, 1, 1, 1),), "navigation", False),
        _PhysicalKey("end", 335, ((16, 1, 1, 1),), "navigation", False),
        _PhysicalKey("page_down", 337, ((17, 1, 1, 1),), "navigation", False),
        _PhysicalKey("up_arrow", 328, ((16, 2, 1, 1),), "navigation", False),
        _PhysicalKey("left_arrow", 331, ((15, 3, 1, 1),), "navigation", False),
        _PhysicalKey("down_arrow", 336, ((16, 3, 1, 1),), "navigation", False),
        _PhysicalKey("right_arrow", 333, ((17, 3, 1, 1),), "navigation", False)
    ]

def _create_numpad_keys():
    return [
        _PhysicalKey("numpad_0", 82, ((18, 3, 2, 1),), "numpad", True),
        _PhysicalKey("numpad_decimal", 83, ((20, 3, 1, 1),), "numpad", True),
        _PhysicalKey("numpad_enter", 284, ((21, 2, 1, 2),), "numpad", False)
    ]

_ANSI_KEYS = [*_create_main_keys(), *_create_navigation_keys(), *_create_numpad_keys()]
_ISO_KEYS = [key for key in _create_main_keys() if key.scan_code not in (28, 43)] + [
    _create_iso_enter(),
    _PhysicalKey("iso_backslash", 86, ((12.75, 2, 1, 1),), "main"),
    *_create_navigation_keys(),
    *_create_numpad_keys()
]
_ANSI_MAP = _KeyboardMap(_ANSI_KEYS)
_ISO_MAP = _KeyboardMap(_ISO_KEYS)