import advanced_automation_utilities.backend.windows.keyboard._keyboard_hook as keyboard_hook_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_input as keyboard_input_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_layout as keyboard_layout_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_map as keyboard_map_backend
import advanced_automation_utilities.backend.windows.keyboard._keyboard_utilities as keyboard_utilities_backend
import advanced_automation_utilities.backend.windows.kill_switch._kill_switch as kill_switch_backend
from types import SimpleNamespace
from dataclasses import FrozenInstanceError
import pytest
import ctypes
import threading

@pytest.fixture(autouse = True)
def _preserve_live_keyboard_hook(monkeypatch):
    for name in ("_hook_function", "_hook_id", "_hook_error", "_hook_thread"):
        monkeypatch.setattr(keyboard_hook_backend, name, getattr(keyboard_hook_backend, name))

class _KeyboardUser32:
    def __init__(self):
        self.sent_inputs = []
        self.key_states = {}
        self.virtual_key_result = 0
        self.next_hook = 99
        self.hook_calls = []
        self.message_results = []
        self.translate_calls = 0
        self.dispatch_calls = 0

    def SendInput(self, count, pointer, _size):
        array_type = keyboard_input_backend._Input * count
        address = ctypes.cast(pointer, ctypes.c_void_p).value
        assert address is not None
        inputs = array_type.from_address(address)
        self.sent_inputs.extend(
            (
                item.keyboard_input.virtual_key_code,
                item.keyboard_input.scan_code,
                item.keyboard_input.flags
            )
            for item in inputs
        )
        return count

    def GetForegroundWindow(self): return 123

    def GetWindowThreadProcessId(self, *_): return 42

    def GetKeyboardLayout(self, _thread_id): return 0x0409

    def MapVirtualKeyExW(self, *_): return 0

    def GetAsyncKeyState(self, key): return self.key_states.get(key, 0)

    def VkKeyScanW(self, _code): return self.virtual_key_result

    def SetWindowsHookExW(self, *arguments):
        self.hook_calls.append(arguments)
        return self.next_hook

    def CallNextHookEx(self, *arguments):
        self.hook_calls.append(arguments)
        return 71

    def GetMessageW(self, *_): return self.message_results.pop(0) if self.message_results else 0

    def TranslateMessage(self, *_): self.translate_calls += 1

    def DispatchMessageW(self, *_): self.dispatch_calls += 1

def test_keyboard_backend_sends_keys_unicode_and_tracks_state(monkeypatch):
    user32 = _KeyboardUser32()
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_utilities_backend, "_get_virtual_key_code", lambda _: (0x41, 7))
    keyboard_input_backend._send_key("A")
    keyboard_input_backend._send_key("A", key_released = True)
    assert user32.sent_inputs[:7] == [
        (keyboard_utilities_backend._SHIFT_VIRTUAL_KEY, 0, 0),
        (keyboard_utilities_backend._CONTROL_VIRTUAL_KEY, 0, 0),
        (keyboard_utilities_backend._ALT_VIRTUAL_KEY, 0, 0),
        (0x41, 0, 0),
        (0x41, 0, keyboard_utilities_backend._KEY_UP),
        (keyboard_utilities_backend._SHIFT_VIRTUAL_KEY, 0, keyboard_utilities_backend._KEY_UP),
        (keyboard_utilities_backend._CONTROL_VIRTUAL_KEY, 0, keyboard_utilities_backend._KEY_UP)
    ]
    assert user32.sent_inputs[7] == (
        keyboard_utilities_backend._ALT_VIRTUAL_KEY, 0, keyboard_utilities_backend._KEY_UP
    )
    user32.sent_inputs.clear()
    monkeypatch.setattr(keyboard_utilities_backend, "_get_virtual_key_code", lambda _: (0x41, 1))
    keyboard_input_backend._send_key("A")
    assert user32.sent_inputs == [(keyboard_utilities_backend._SHIFT_VIRTUAL_KEY, 0, 0), (0x41, 0, 0)]
    user32.sent_inputs.clear()
    keyboard_input_backend._send_unicode_key_down("A😀")
    assert [(key, scan, flags) for key, scan, flags in user32.sent_inputs] == [
        (0, 0x41, keyboard_utilities_backend._UNICODE),
        (0, 0xD83D, keyboard_utilities_backend._UNICODE),
        (0, 0xDE00, keyboard_utilities_backend._UNICODE)
    ]
    user32.sent_inputs.clear()
    keyboard_input_backend._send_unicode_key_up("A😀")
    assert [(key, scan, flags) for key, scan, flags in user32.sent_inputs] == [
        (0, 0x41, keyboard_utilities_backend._UNICODE | keyboard_utilities_backend._KEY_UP),
        (0, 0xD83D, keyboard_utilities_backend._UNICODE | keyboard_utilities_backend._KEY_UP),
        (0, 0xDE00, keyboard_utilities_backend._UNICODE | keyboard_utilities_backend._KEY_UP)
    ]
    monkeypatch.undo()
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    user32.virtual_key_result = 0x0201
    assert keyboard_utilities_backend._get_virtual_key_code("SHIFT") == (keyboard_utilities_backend._SHIFT_VIRTUAL_KEY, 0)
    assert keyboard_utilities_backend._get_virtual_key_code("?") == (1, 2)
    assert keyboard_utilities_backend._get_virtual_key_code((0x41, 1)) == (0x41, 1)
    user32.sent_inputs.clear()
    keyboard_input_backend._send_key((0x41, 1))
    assert user32.sent_inputs == [(keyboard_utilities_backend._SHIFT_VIRTUAL_KEY, 0, 0), (0x41, 0, 0)]
    user32.virtual_key_result = -1
    for key in ("?", "not-a-key"):
        with pytest.raises(KeyError, match = "not valid or supported"):
            keyboard_utilities_backend._get_virtual_key_code(key)
    monkeypatch.setattr(keyboard_utilities_backend, "_get_virtual_key_code", lambda _: (42, 0))
    monkeypatch.setattr(keyboard_hook_backend, "_key_states", {})
    keyboard_hook_backend._key_states[42] = True
    assert keyboard_hook_backend._is_pressed("key") is True
    keyboard_hook_backend._key_states[42] = False
    user32.key_states[42] = keyboard_utilities_backend._KEY_PRESSED
    assert keyboard_hook_backend._is_pressed("key") is True
    user32.key_states[42] = 0
    assert keyboard_hook_backend._is_pressed("key") is False

def test_keyboard_backend_sends_physical_scan_codes_and_extended_key_flags(monkeypatch):
    user32 = _KeyboardUser32()
    keyboard_api = SimpleNamespace(
        SendInput = user32.SendInput,
        GetForegroundWindow = user32.GetForegroundWindow,
        GetWindowThreadProcessId = user32.GetWindowThreadProcessId,
        GetKeyboardLayout = lambda _thread_id: 0x0409,
        MapVirtualKeyExW = lambda virtual_key, map_type, _layout: (
            {0x10: 0x2A, 0x25: 0x4B, 0x41: 0x1E}.get(virtual_key, 0)
            if map_type == keyboard_layout_backend._MAP_VIRTUAL_KEY_TO_EXTENDED_SCAN_CODE else 0
        )
    )
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", keyboard_api)
    keyboard_input_backend._send_key("left_arrow")
    keyboard_input_backend._send_key("left_arrow", key_released = True)
    keyboard_input_backend._send_key((0x41, 1))
    keyboard_input_backend._send_key((0x41, 1), key_released = True)
    assert user32.sent_inputs == [
        (0, 0x4B, keyboard_utilities_backend._SCAN_CODE | keyboard_utilities_backend._EXTENDED_KEY),
        (
            0,
            0x4B,
            keyboard_utilities_backend._SCAN_CODE
            | keyboard_utilities_backend._EXTENDED_KEY
            | keyboard_utilities_backend._KEY_UP
        ),
        (0, 0x2A, keyboard_utilities_backend._SCAN_CODE),
        (0, 0x1E, keyboard_utilities_backend._SCAN_CODE),
        (0, 0x1E, keyboard_utilities_backend._SCAN_CODE | keyboard_utilities_backend._KEY_UP),
        (0, 0x2A, keyboard_utilities_backend._SCAN_CODE | keyboard_utilities_backend._KEY_UP)
    ]

@pytest.mark.parametrize(
    "key_name, scan_code",
    [
        ("page_up", 0x49),
        ("page_down", 0x51),
        ("end", 0x4F),
        ("home", 0x47),
        ("left_arrow", 0x4B),
        ("up_arrow", 0x48),
        ("right_arrow", 0x4D),
        ("down_arrow", 0x50),
        ("insert", 0x52),
        ("delete", 0x53),
        ("print_screen", 0x37),
        ("num_lock", 0x45),
        ("numpad_enter", 0x1C)
    ]
)
def test_keyboard_layout_maps_extended_key_names_even_without_api_prefix(key_name, scan_code, monkeypatch):
    monkeypatch.setattr(
        keyboard_utilities_backend, "_user32", SimpleNamespace(MapVirtualKeyExW = lambda *_: 0)
    )
    assert keyboard_layout_backend._get_scan_code_by_virtual_key(0, 0, key_name) == (scan_code, True)

def test_keyboard_backend_releases_a_key_using_the_layout_from_key_down(monkeypatch):
    user32 = _KeyboardUser32()
    active_layout = [0x0409]
    keyboard_api = SimpleNamespace(
        SendInput = user32.SendInput,
        GetForegroundWindow = user32.GetForegroundWindow,
        GetWindowThreadProcessId = user32.GetWindowThreadProcessId,
        GetKeyboardLayout = lambda _thread_id: active_layout[0],
        MapVirtualKeyExW = lambda virtual_key, map_type, layout: (
            {0x41: 0x1E if layout == 0x0409 else 0x10}.get(virtual_key, 0)
            if map_type == keyboard_layout_backend._MAP_VIRTUAL_KEY_TO_EXTENDED_SCAN_CODE else 0
        )
    )
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", keyboard_api)
    keyboard_input_backend._send_key("a")
    active_layout[0] = 0x040C
    keyboard_input_backend._send_key("a", key_released = True)
    assert user32.sent_inputs == [
        (0, 0x1E, keyboard_utilities_backend._SCAN_CODE),
        (0, 0x1E, keyboard_utilities_backend._SCAN_CODE | keyboard_utilities_backend._KEY_UP)
    ]

@pytest.mark.parametrize("mapped_scan_code", [0, 0xE11D])
def test_keyboard_backend_falls_back_to_virtual_keys_without_standard_scan_codes(
    mapped_scan_code, monkeypatch
):
    user32 = _KeyboardUser32()
    keyboard_api = SimpleNamespace(
        SendInput = user32.SendInput,
        GetForegroundWindow = user32.GetForegroundWindow,
        GetWindowThreadProcessId = user32.GetWindowThreadProcessId,
        GetKeyboardLayout = lambda _thread_id: 0x0409,
        MapVirtualKeyExW = lambda *_: mapped_scan_code
    )
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", keyboard_api)
    keyboard_input_backend._send_key("pause")
    assert user32.sent_inputs == [(0x13, 0, 0)]

def test_keyboard_send_input_error_raises_winerror(monkeypatch):
    calls = []

    def fake_send_input(count, pointer, size):
        calls.append(True)
        return 1 if len(calls) == 1 else 0

    failing_user32 = _KeyboardUser32()
    monkeypatch.setattr(failing_user32, "SendInput", fake_send_input)
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", failing_user32)
    monkeypatch.setattr(keyboard_input_backend.ctypes, "get_last_error", lambda: 5)
    keyboard_input_backend._send_unicode_key_down("a")
    with pytest.raises(OSError): keyboard_input_backend._send_unicode_key_up("a")
    monkeypatch.setattr(failing_user32, "SendInput", lambda count, pointer, size: count - 1)
    with pytest.raises(OSError): keyboard_input_backend._send_unicode_key_up("a")
    monkeypatch.setattr(failing_user32, "SendInput", lambda count, pointer, size: count - 1)
    with pytest.raises(OSError): keyboard_input_backend._send_key("a")

def test_keyboard_active_layout_caps_lock_and_virtual_key(monkeypatch):
    layout_user32 = SimpleNamespace(
        GetForegroundWindow = lambda: 123,
        GetWindowThreadProcessId = lambda *_: 42,
        GetKeyboardLayout = lambda thread_id: 0x0409,
        GetKeyState = lambda virtual_key: 1,
        MapVirtualKeyExW = lambda *_: 0,
        VkKeyScanExW = lambda character, layout: 0x0100 | ord("A")
    )
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", layout_user32)
    assert keyboard_layout_backend._get_active_keyboard_layout() == 0x0409
    assert keyboard_layout_backend._is_caps_lock_active() is True
    keyboard_layout_backend._keyboard_layout_maps.clear()
    keyboard_map = keyboard_layout_backend._get_keyboard_layout_map(0x0409)
    assert keyboard_map is not None
    assert keyboard_layout_backend._get_keyboard_layout_map(0x0409) is keyboard_map
    assert keyboard_layout_backend._get_character_action("A") == (0x41, 1)
    assert keyboard_layout_backend._get_character_action("😀") is None

def test_keyboard_layout_backend_handles_layout_and_key_mapping_paths(monkeypatch):
    for foreground_window, thread_id, expected_layout in ((0, 42, 100), (123, 0, 100), (123, 42, 142)):
        monkeypatch.setattr(
            keyboard_utilities_backend,
            "_user32",
            SimpleNamespace(
                GetForegroundWindow = lambda: foreground_window,
                GetWindowThreadProcessId = lambda *_: thread_id,
                GetKeyboardLayout = lambda layout_thread_id: 100 + layout_thread_id
            )
        )
        assert keyboard_layout_backend._get_active_keyboard_layout() == expected_layout
    monkeypatch.setattr(
        keyboard_utilities_backend,
        "_user32",
        SimpleNamespace(MapVirtualKeyExW = lambda *_: 0, ToUnicodeEx = lambda *_: 1)
    )
    assert keyboard_layout_backend._unicode_character_for_key_with_modifiers(16, 0, 0) is None
    monkeypatch.setattr(
        keyboard_utilities_backend,
        "_user32",
        SimpleNamespace(MapVirtualKeyExW = lambda *_: 65, ToUnicodeEx = lambda *_: 0)
    )
    assert keyboard_layout_backend._unicode_character_for_key_with_modifiers(16, 0, 0) is None
    observed_states = []

    def to_unicode(virtual_key, scan_code, keyboard_state, buffer, *_):
        observed_states.append(tuple(keyboard_state[index] for index in (0x10, 0x11, 0x12)))
        buffer.value = "q" if not keyboard_state[0x10] else "Q"
        return 1

    layout_calls = []
    user32 = SimpleNamespace(
        GetForegroundWindow = lambda: 123,
        GetWindowThreadProcessId = lambda *_: 42,
        GetKeyboardLayout = lambda thread_id: layout_calls.append(thread_id) or 100 + thread_id,
        GetKeyState = lambda _: 1,
        MapVirtualKeyExW = lambda code, map_type, _layout: (
            code if map_type == 1 else {65: 16}.get(code, 0)
        ),
        ToUnicodeEx = to_unicode,
        VkKeyScanExW = lambda character, _layout: {
            "A": 0x0141, "x": -1, "e": 0x0845
        }.get(character, 0x0042)
    )
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_layout_backend, "_keyboard_layout_maps", {})
    assert keyboard_layout_backend._unicode_character_for_key(16, 0, True) == "Q"
    assert observed_states[-1] == (0x80, 0, 0)
    assert keyboard_layout_backend._unicode_character_for_key_with_modifiers(16, 0, 7) == "Q"
    assert observed_states[-1] == (0x80, 0x80, 0x80)
    ansi_layout = 0x1000
    iso_layout = 0x2000

    def map_character(virtual_key, scan_code, keyboard_state, buffer, *_):
        if scan_code in (0x56, 0x2B):
            buffer.value = "same" if ansi_layout == active_layout else (
                "right" if scan_code == 0x56 else "left"
            )
            return 1
        if scan_code == 16:
            buffer.value = "q" if not keyboard_state[0x10] else "Q"
            return 1
        return 0

    active_layout = ansi_layout
    user32.ToUnicodeEx = map_character
    ansi_map = keyboard_layout_backend._get_keyboard_layout_map(ansi_layout)
    assert ansi_map.keys is keyboard_map_backend._ANSI_MAP.keys
    assert ansi_map.layout_characters[16] == ("q", "Q")
    assert keyboard_layout_backend._get_keyboard_layout_map(ansi_layout) is ansi_map
    active_layout = iso_layout
    iso_map = keyboard_layout_backend._get_keyboard_layout_map(iso_layout)
    assert iso_map.keys is keyboard_map_backend._ISO_MAP.keys
    mapped_key = keyboard_layout_backend._get_key_by_virtual_key(65, iso_layout)
    assert mapped_key is not None
    assert mapped_key.name == "q"
    assert keyboard_layout_backend._get_key_by_virtual_key(66, iso_layout) is None
    assert keyboard_layout_backend._get_character_action("A", ansi_layout) == (0x41, 1)
    assert keyboard_layout_backend._get_character_action("x", ansi_layout) is None
    assert keyboard_layout_backend._get_character_action("e", ansi_layout) is None
    assert keyboard_layout_backend._get_character_action("B") == (0x42, 0)
    with pytest.raises(TypeError): keyboard_layout_backend._get_character_action("")
    with pytest.raises(TypeError): keyboard_layout_backend._get_character_action("ab")
    assert keyboard_layout_backend._is_caps_lock_active() is True
    user32.GetKeyState = lambda _: 0
    assert keyboard_layout_backend._is_caps_lock_active() is False

def test_keyboard_backend_returns_none_for_an_unmappable_virtual_key():
    with pytest.raises(KeyError): keyboard_utilities_backend._get_virtual_key_code("\U0001F600")

def test_keyboard_map_finds_valid_neighbors_and_ignores_invalid_candidates(monkeypatch):
    source = keyboard_map_backend._PhysicalKey("a", 1, ((0, 0, 1, 1),), "main")
    nearby = keyboard_map_backend._PhysicalKey("b", 2, ((2, 0, 1, 1),), "main")
    nearby_without_characters = keyboard_map_backend._PhysicalKey("c", 3, ((0, 2, 1, 1),), "main")
    nearby_non_character = keyboard_map_backend._PhysicalKey("shift", 4, ((0, 1, 1, 1),), "main", False)
    other_cluster = keyboard_map_backend._PhysicalKey("function", 5, ((0, 1, 1, 1),), "function")
    far_key = keyboard_map_backend._PhysicalKey("e", 7, ((20, 0, 1, 1),), "main")
    keyboard_map = keyboard_map_backend._KeyboardMap(
        (
            source, nearby, nearby_without_characters, nearby_non_character, other_cluster, far_key
        ),
        {nearby.scan_code: ("b", "B")}
    )
    selected_candidates = []

    def choose_candidate(candidates, weights, k):
        selected_candidates.append((candidates, weights, k))
        return [candidates[0]]

    monkeypatch.setattr(keyboard_map_backend.random, "choices", choose_candidate)
    assert keyboard_map._select_neighbor(99) is None
    assert keyboard_map._select_neighbor(source.scan_code) is nearby
    assert keyboard_map_backend._KeyboardMap(keyboard_map.keys)._select_neighbor(source.scan_code) is None
    candidates, weights, count = selected_candidates[0]
    assert candidates == [(nearby, 1)]
    assert weights == pytest.approx([0.05])
    assert count == 1

def test_physical_key_is_an_immutable_class_instance():
    key = keyboard_map_backend._PhysicalKey("a", 30, ((0, 0, 1, 1),), "main")
    assert not isinstance(key, tuple)
    assert key.produces_characters is True
    with pytest.raises(FrozenInstanceError): setattr(key, "name", "b")

def test_physical_keyboard_maps_have_multiple_enter_shapes():
    ansi_enter = next(key for key in keyboard_map_backend._ANSI_MAP.keys if key.name == "enter")
    iso_enter = next(key for key in keyboard_map_backend._ISO_MAP.keys if key.name == "enter")
    assert len(ansi_enter.rectangles) == 1
    assert len(iso_enter.rectangles) == 2

def test_physical_keyboard_map_only_selects_neighbors_that_produce_characters(monkeypatch):
    candidate_names = []
    monkeypatch.setattr(
        keyboard_map_backend.random,
        "choices",
        lambda candidates, **_arguments: candidate_names.append({key.name for key, _ in candidates})
        or [candidates[0]]
    )
    ansi_keys = keyboard_map_backend._ANSI_MAP.keys
    keyboard_map = keyboard_map_backend._KeyboardMap(
        ansi_keys, {key.scan_code: (key.name, key.name) for key in ansi_keys}
    )
    for scan_code in (16, 34): keyboard_map._select_neighbor(scan_code)
    assert candidate_names[0] >= {"1", "2", "a", "w", "s"}
    assert candidate_names[1] >= {"b", "f", "h", "t", "v", "y"}
    assert not (candidate_names[0] | candidate_names[1]) & {"tab", "caps_lock", "left_shift"}

def test_keyboard_backend_blocking_kill_switch_and_hook_lifecycle(monkeypatch):
    user32 = _KeyboardUser32()
    real_ensure_hook = keyboard_hook_backend._ensure_hook
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_blocked_keys", set())
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", None)
    ensure_calls = []
    monkeypatch.setattr(keyboard_hook_backend, "_ensure_hook", lambda: ensure_calls.append("ensure"))
    monkeypatch.setattr(
        keyboard_utilities_backend,
        "_get_virtual_key_code",
        lambda key: {"a": (65, 0)}[key]
    )
    keyboard_hook_backend._block_key("a")
    keyboard_hook_backend._unblock_key("a")
    keyboard_hook_backend._unblock_key("a")
    assert ensure_calls == ["ensure"]
    assert keyboard_hook_backend._blocked_keys == set()
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_keys", ())
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_modifiers", [])
    kill_switch_backend._enable_kill_switch(("ctrl", "a"))
    assert kill_switch_backend._kill_switch_enabled is True
    assert kill_switch_backend._kill_switch_keys == (65,)
    assert kill_switch_backend._kill_switch_modifiers == [(0xA2, 0xA3)]
    assert ensure_calls == ["ensure", "ensure"]
    kill_switch_backend._disable_kill_switch()
    assert kill_switch_backend._kill_switch_enabled is False

    class FakeEvent:
        def __init__(self):
            self.clear_calls = 0
            self.wait_calls = 0

        def clear(self): self.clear_calls += 1

        def wait(self): self.wait_calls += 1

        def set(self): pass

    class FakeThread:
        def __init__(self, target, daemon):
            self.target = target
            self.daemon = daemon
            self.started = False

        def start(self): self.started = True

        def is_alive(self): return False

    event = FakeEvent()
    monkeypatch.setattr(keyboard_hook_backend, "_ensure_hook", real_ensure_hook)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_ready_event", event)
    monkeypatch.setattr(keyboard_hook_backend.threading, "Thread", FakeThread)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_thread", None)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", 100)
    keyboard_hook_backend._ensure_hook()
    hook_thread = keyboard_hook_backend._hook_thread
    assert isinstance(hook_thread, FakeThread)
    assert hook_thread.started is True
    assert (event.clear_calls, event.wait_calls) == (1, 1)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_thread", None)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", 0)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_error", 1_460)
    with pytest.raises(
        OSError, match = "Failed to install low-level keyboard hook"
    ) as hook_installation_error: keyboard_hook_backend._ensure_hook()
    assert hook_installation_error.value.args[0] == 1_460

    class LiveThread:
        def is_alive(self): return True

    monkeypatch.setattr(keyboard_hook_backend, "_hook_thread", LiveThread())
    keyboard_hook_backend._ensure_hook()
    assert (event.clear_calls, event.wait_calls) == (2, 2)

def test_keyboard_hook_worker_records_error_when_installation_fails(monkeypatch):
    user32 = SimpleNamespace(SetWindowsHookExW = lambda *args: 0)
    fake_event = SimpleNamespace(set = lambda: None)
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_HookProcedure", lambda function: function)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_ready_event", fake_event)
    monkeypatch.setattr(keyboard_hook_backend.ctypes, "get_last_error", lambda: 1_234)
    keyboard_hook_backend._hook_error = 0
    keyboard_hook_backend._hook_id = None
    keyboard_hook_backend._hook_worker()
    assert keyboard_hook_backend._hook_id == 0
    assert keyboard_hook_backend._hook_error == 1_234

def test_keyboard_backend_matches_generic_keys_on_both_sides_of_the_keyboard(monkeypatch):
    user32 = _KeyboardUser32()
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_blocked_keys", set())
    monkeypatch.setattr(keyboard_hook_backend, "_key_states", {})
    monkeypatch.setattr(keyboard_hook_backend, "_ensure_hook", lambda: None)
    monkeypatch.setattr(keyboard_hook_backend, "_unhook_if_idle", lambda: None)
    keyboard_hook_backend._block_key("SHIFT")
    assert keyboard_hook_backend._blocked_keys == {0xA0, 0xA1}
    keyboard_hook_backend._unblock_key("left_shift")
    assert keyboard_hook_backend._blocked_keys == {0xA1}
    assert keyboard_hook_backend._is_pressed("shift") is False
    keyboard_hook_backend._key_states[0xA1] = True
    assert keyboard_hook_backend._is_pressed("shift") is True
    assert keyboard_hook_backend._is_pressed("left_shift") is False
    assert keyboard_hook_backend._is_pressed("right_shift") is True
    user32.key_states[0x5C] = keyboard_utilities_backend._KEY_PRESSED
    assert keyboard_hook_backend._is_pressed("windows") is True
    assert keyboard_hook_backend._is_pressed("left_windows") is False

def test_keyboard_hook_worker_handles_down_up_blocked_and_kill_switch_events(monkeypatch):
    user32 = _KeyboardUser32()
    user32.message_results = [1, 0]
    fake_event = SimpleNamespace(set = lambda: None)
    triggered = []
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_HookProcedure", lambda function: function)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_ready_event", fake_event)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", None)
    monkeypatch.setattr(keyboard_hook_backend, "_key_states", {})
    monkeypatch.setattr(keyboard_hook_backend, "_blocked_keys", {8})
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_keys", (9,))
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_modifiers", [(17,)])
    monkeypatch.setattr(kill_switch_backend, "_trigger_kill_switch", lambda: triggered.append(True))
    keyboard_hook_backend._hook_worker()
    handler = keyboard_hook_backend._hook_function
    assert handler is not None

    def invoke(hook_code, message, virtual_key, flags = 0):
        hook = keyboard_hook_backend._KeyboardHookStruct(virtual_key_code = virtual_key, flags = flags)
        return handler(hook_code, message, ctypes.byref(hook))

    assert invoke(-1, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 1) == 71
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 7) == 71
    assert keyboard_hook_backend._key_states[7] is True
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_SYSTEM_KEY_UP, 7) == 71
    assert keyboard_hook_backend._key_states[7] is False
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 8) == 1
    assert invoke(
        0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 8, keyboard_utilities_backend._INJECTED
    ) == 71
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_UP, 8) == 1
    assert invoke(0, 0, 7) == 71
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_enabled", True)
    keyboard_hook_backend._key_states[17] = True
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_SYSTEM_KEY_DOWN, 9) == 1
    assert triggered == [True]
    keyboard_hook_backend._key_states[17] = False
    user32.key_states[17] = 0
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 9) == 71
    user32.key_states[17] = keyboard_utilities_backend._KEY_PRESSED
    assert invoke(0, keyboard_utilities_backend._WINDOW_MESSAGE_KEY_DOWN, 9) == 1
    assert triggered == [True, True]
    assert user32.translate_calls == 1
    assert user32.dispatch_calls == 1

def test_uninstalling_idle_keyboard_hook_joins_its_worker_thread(monkeypatch):
    class ThreadWithNativeId:
        def __init__(self):
            self.native_id = 1_234
            self.joined = False

        def is_alive(self): return True

        def join(self, timeout = None): self.joined = True

    unhook_calls = []
    user32 = SimpleNamespace(
        UnhookWindowsHookEx = lambda hook_id: unhook_calls.append(("unhook", hook_id)) or True,
        PostThreadMessageW = lambda thread_id, message, wparam, lparam: (
            unhook_calls.append(("post", thread_id, message)) or True
        )
    )
    fake_thread = ThreadWithNativeId()
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", 42)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_thread", fake_thread)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_function", "func")
    monkeypatch.setattr(keyboard_hook_backend, "_blocked_keys", set())
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_enabled", False)
    monkeypatch.setattr(keyboard_hook_backend, "_key_states", {65: True})
    keyboard_hook_backend._unhook_if_idle()
    assert unhook_calls == [("unhook", 42), ("post", 1_234, 0x0012)]
    assert fake_thread.joined is True
    assert keyboard_hook_backend._hook_id is None
    assert keyboard_hook_backend._hook_thread is None
    assert keyboard_hook_backend._hook_function is None
    assert keyboard_hook_backend._key_states == {}

def test_uninstalling_idle_keyboard_hook_without_a_worker_thread(monkeypatch):
    unhook_calls = []
    monkeypatch.setattr(
        keyboard_utilities_backend,
        "_user32",
        SimpleNamespace(UnhookWindowsHookEx = lambda hook_id: unhook_calls.append(hook_id))
    )
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", 99)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_thread", None)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_function", "func")
    monkeypatch.setattr(keyboard_hook_backend, "_blocked_keys", set())
    monkeypatch.setattr(kill_switch_backend, "_kill_switch_enabled", False)
    keyboard_hook_backend._unhook_if_idle()
    assert unhook_calls == [99]
    assert keyboard_hook_backend._hook_id is None
    assert keyboard_hook_backend._hook_function is None

def test_failed_keyboard_hook_installation_does_not_start_message_loop(monkeypatch):
    user32 = _KeyboardUser32()
    user32.next_hook = 0
    ready_event = threading.Event()
    monkeypatch.setattr(keyboard_utilities_backend, "_user32", user32)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_ready_event", ready_event)
    monkeypatch.setattr(keyboard_hook_backend, "_HookProcedure", lambda function: function)
    monkeypatch.setattr(keyboard_hook_backend, "_hook_id", None)
    keyboard_hook_backend._hook_worker()
    assert keyboard_hook_backend._hook_id == 0
    assert ready_event.is_set()
    assert user32.translate_calls == 0
    assert user32.dispatch_calls == 0