from advanced_automation_utilities import Scheduler
from advanced_automation_utilities.mouse import Mouse, MousePhysics, _move, _wander
from advanced_automation_utilities.mouse._move import _Move
from advanced_automation_utilities.mouse._click import _Click
from advanced_automation_utilities.mouse._drag_and_drop import _DragAndDrop
from advanced_automation_utilities.mouse._scroll import _Scroll
from advanced_automation_utilities.mouse._scroll_until import _ScrollUntil
from advanced_automation_utilities.mouse._wander_until import _WanderUntil
from advanced_automation_utilities._kill_switch_event import _KILL_SWITCH_EVENT
import advanced_automation_utilities.mouse.mouse as mouse_module
import advanced_automation_utilities.mouse._mouse_action as mouse_action_module
import advanced_automation_utilities.mouse._move as move_module
import advanced_automation_utilities.mouse._hold_click as hold_click_module
import advanced_automation_utilities.mouse._release_click as release_click_module
import advanced_automation_utilities.mouse._base_click as base_click_module
import advanced_automation_utilities.mouse._click as click_module
import advanced_automation_utilities.mouse._drag_and_drop as drag_module
import advanced_automation_utilities.mouse._scroll as scroll_module
import advanced_automation_utilities.mouse._scroll_until as scroll_until_module
import advanced_automation_utilities.mouse._wander as wander_module
import advanced_automation_utilities.mouse._wander_until as wander_until_module
import advanced_automation_utilities.mouse._run_until as run_until_module
import advanced_automation_utilities.mouse._coordinates as coordinates_module
import advanced_automation_utilities.mouse._pixel_color as pixel_color_module
import advanced_automation_utilities.mouse._pixel_matches_color as pixel_matches_color_module
import advanced_automation_utilities.mouse._on_screen as on_screen_module
from tests.fakes import FakeTiming
from hypothesis import strategies, settings, given
from types import SimpleNamespace
from dataclasses import FrozenInstanceError
import time
import pytest
import math
import itertools
import threading

class FakeMouse:
    def __init__(self, start_x = 960, start_y = 540):
        self.x = start_x
        self.y = start_y

    def set_position(self, x, y):
        self.x = int(x)
        self.y = int(y)

    def get_position(self): return (self.x, self.y)

@pytest.fixture
def fake_mouse(monkeypatch):
    mouse = FakeMouse()
    monkeypatch.setattr(move_module, "_set_cursor_position", mouse.set_position)
    monkeypatch.setattr(move_module, "_get_cursor_position", mouse.get_position)
    monkeypatch.setattr(wander_module, "_get_cursor_position", mouse.get_position)
    return mouse

def set_fake_clock(monkeypatch, time_values):
    time_values = iter(time_values)
    last_value = [0]

    def get_time():
        last_value[0] = next(time_values, last_value[0])
        return last_value[0]

    for module in (move_module, wander_module, run_until_module):
        monkeypatch.setattr(module, "_get_active_time", get_time)

class InlineThread:
    def __init__(self, target, daemon):
        self.target = target
        self.joined = False

    def start(self): self.target()

    def is_alive(self): return False

    def join(self): self.joined = True

class WaitingThread(InlineThread):
    def start(self): pass

    def is_alive(self): return True

@pytest.fixture
def run_until_environment(monkeypatch):
    timing = FakeTiming()
    threads = []
    monkeypatch.setattr(run_until_module, "Timing", lambda: timing)

    def use_threads(thread_class):
        monkeypatch.setattr(
            run_until_module.threading,
            "Thread",
            lambda target, daemon: threads.append(thread_class(target, daemon)) or threads[-1]
        )

    use_threads(InlineThread)
    return SimpleNamespace(timing = timing, threads = threads, use_threads = use_threads)

@pytest.fixture
def wander_environment(monkeypatch):
    timing = FakeTiming()
    moves = []
    monkeypatch.setattr(wander_module, "_get_active_time", lambda: timing.now)
    monkeypatch.setattr(
        wander_module,
        "_Wait",
        lambda duration: SimpleNamespace(execute = lambda stop_event = None: timing.wait(duration))
    )
    monkeypatch.setattr(
        wander_module,
        "_Move",
        lambda x, y, physics: SimpleNamespace(
            execute = lambda stop_event = None: moves.append((x, y))
        )
    )
    monkeypatch.setattr(wander_module._Wander, "_get_next_target", lambda *_: (10, 20))
    monkeypatch.setattr(wander_module, "Screen", lambda: SimpleNamespace(work_area = (0, 0, 100, 100)))
    return SimpleNamespace(timing = timing, moves = moves)

def test_mouse_facade_and_query_delegation(monkeypatch):
    recorded_calls = []
    for action_attribute, action_name in (
        ("_Move", "move"),
        ("_DragAndDrop", "drag"),
        ("_Scroll", "scroll"),
        ("_ScrollUntil", "scroll-until"),
        ("_Wander", "wander"),
        ("_WanderUntil", "wander-until")
    ):
        monkeypatch.setattr(
            mouse_module,
            action_attribute,
            lambda *arguments, action_name = action_name, **keyword_arguments: SimpleNamespace(
                execute = lambda: recorded_calls.append(
                    (action_name, arguments, keyword_arguments)
                ) or action_name
            )
        )
    mouse = mouse_module.Mouse()
    mouse.move(1, 2)
    mouse.drag_and_drop(1, 2, 3, 4)
    mouse.scroll(5, "up")
    mouse.scroll_until(lambda: True, additional_wait = 0.5)
    mouse.wander(0)
    mouse.wander_until(lambda: True, additional_wait = 0.25)
    assert [name for name, _, _ in recorded_calls] == [
        "move", "drag", "scroll", "scroll-until", "wander", "wander-until"
    ]
    recorded_arguments = {name: keyword_arguments for name, _, keyword_arguments in recorded_calls}
    assert recorded_arguments["scroll-until"]["additional_wait"] == 0.5
    assert recorded_arguments["wander-until"]["additional_wait"] == 0.25
    monkeypatch.setattr(coordinates_module, "_get_cursor_position", lambda: (4, 5))
    monkeypatch.setattr(
        mouse_module, "_GetPixelColor", lambda format: SimpleNamespace(execute = lambda: (4, 5, format))
    )
    captured_tolerances = []
    monkeypatch.setattr(
        mouse_module,
        "_PixelMatchesColor",
        lambda **arguments: SimpleNamespace(
            execute = lambda: captured_tolerances.append(arguments["tolerance"]) or True
        )
    )
    monkeypatch.setattr(
        mouse_module, "_IsOnScreen", lambda **arguments: SimpleNamespace(execute = lambda: True)
    )
    mouse = mouse_module.Mouse()
    assert mouse.coordinates == (4, 5)
    assert mouse.x == 4 and mouse.y == 5
    assert mouse.pixel_color("hexadecimal") == (4, 5, "hexadecimal")
    assert mouse.pixel_matches_color("#040506") is True
    assert captured_tolerances == [0.9]
    assert mouse.on_screen(region = (0, 0, 10, 10)) is True

def test_mouse_returns_integer_pointer_coordinates():
    x, y = Mouse().coordinates
    assert isinstance(x, int) and isinstance(y, int)

def test_mouse_query_actions_read_coordinates_and_delegate_to_screen(monkeypatch):
    calls = []

    class FakeScreen:
        def pixel_color(self, x, y, format):
            calls.append(("pixel_color", x, y, format))
            return "#040506"

        def pixel_matches_color(self, **arguments):
            calls.append(("pixel_matches_color", arguments))
            return True

        def on_screen(self, x, y, **arguments):
            calls.append(("on_screen", x, y, arguments))
            return True

    for module in (pixel_color_module, pixel_matches_color_module, on_screen_module):
        monkeypatch.setattr(module, "_GetCoordinates", lambda: SimpleNamespace(execute = lambda: (4, 5)))
        monkeypatch.setattr(module, "Screen", FakeScreen)
    assert pixel_color_module._GetPixelColor(format = "hexadecimal").execute() == "#040506"
    assert pixel_matches_color_module._PixelMatchesColor(
        expected_color = "#040506", tolerance = 0.1
    ).execute() is True
    expected_colors = ((0, 0, 0), (255, 255, 255))
    expected_color_iterator = (color for color in expected_colors)
    assert pixel_matches_color_module._PixelMatchesColor(
        expected_color = expected_color_iterator, tolerance = 0.9
    ).execute() is True
    assert on_screen_module._IsOnScreen(region = (0, 0, 10, 10), monitor_index = 1).execute() is True
    assert calls == [
        ("pixel_color", 4, 5, "hexadecimal"),
        ("pixel_matches_color", {"x": 4, "y": 5, "expected_color": "#040506", "tolerance": 0.1}),
        ("pixel_matches_color", {
            "x": 4, "y": 5, "expected_color": expected_color_iterator, "tolerance": 0.9
        }),
        ("on_screen", 4, 5, {"region": (0, 0, 10, 10), "monitor_index": 1})
    ]

def test_mouse_coordinates_inside_async_function_are_read_on_the_worker(monkeypatch):
    observed_threads = []

    def get_coordinates():
        observed_threads.append(threading.current_thread())
        return (10, 20)

    monkeypatch.setattr(coordinates_module, "_get_cursor_position", get_coordinates)
    mouse = Mouse()
    task = Scheduler().once(lambda: sum(mouse.coordinates))
    assert task.wait(timeout = 2) is True
    assert task.result == 30
    assert not hasattr(task, "results")
    assert not hasattr(mouse, "results")
    assert observed_threads[0].name.startswith("scheduler_thread_")

def test_abstract_mouse_action_probe():
    class MouseActionProbe(mouse_action_module._MouseAction):
        def execute(self): return super().execute()

    assert MouseActionProbe().physics is not None
    assert MouseActionProbe(mouse_module.MousePhysics()).physics is not None
    assert MouseActionProbe().execute() is None

def test_abstract_run_until_probe():
    class RunUntilProbe(run_until_module._RunUntil):
        def _run_in_background(self, stop_event): return super()._run_in_background(stop_event)

    assert RunUntilProbe(lambda: True)._run_in_background(None) is None

def test_mouse_physics_is_immutable():
    physics = MousePhysics(speed = 500)
    with pytest.raises(FrozenInstanceError): setattr(physics, "speed", 1)

@given(
    start_x = strategies.integers(0, 1_920),
    start_y = strategies.integers(0, 1_080),
    target_x = strategies.integers(0, 1_920),
    target_y = strategies.integers(0, 1_080),
    target_radius = strategies.integers(0, 250),
    speed = strategies.floats(min_value = 50, max_value = 4_000, allow_nan = False),
    inconsistency = strategies.floats(min_value = 0, max_value = 1, allow_nan = False),
    readjustment_duration_ratio = strategies.floats(min_value = 0, max_value = 0.9, allow_nan = False)
)
@settings(deadline = None)
def test_move_arrives_within_target_radius(
    start_x,
    start_y,
    target_x,
    target_y,
    target_radius,
    speed,
    inconsistency,
    readjustment_duration_ratio,
    fake_mouse,
    monkeypatch
):
    monkeypatch.setattr(move_module.Timing, "wait", lambda self, duration: None)
    fake_mouse.set_position(start_x, start_y)
    physics = MousePhysics(
        target_radius = target_radius,
        speed = speed,
        inconsistency = inconsistency,
        readjustment_duration_ratio = readjustment_duration_ratio
    )
    _move._Move(target_x, target_y, physics = physics).execute()
    final_x, final_y = fake_mouse.get_position()
    distance = math.hypot(final_x - target_x, final_y - target_y)
    assert int(distance) <= target_radius

def test_inconsistent_move_reaches_target_without_readjustment_time(fake_mouse):
    fake_mouse.set_position(0, 0)
    physics = MousePhysics(
        speed = 50, inconsistency = 1, target_radius = 0, readjustment_duration_ratio = 0
    )
    _Move(0, 1, physics = physics).execute()
    assert fake_mouse.get_position() == (0, 1)

def test_move_helper_paths_and_time_limited_phase_execution(fake_mouse, monkeypatch):
    monkeypatch.setattr(move_module, "_apply_variation", lambda value, variation: value / 2)
    speed_move = move_module._Move(
        10,
        10,
        MousePhysics(
            speed = 100,
            speed_variation = 0.5,
            base_duration = 2,
            base_duration_variation = 0.5,
            inconsistency = 1
        )
    )
    assert speed_move._calculate_speed_and_duration(10) == (50, pytest.approx(1.2))
    duration_move = move_module._Move(10, 10, MousePhysics(duration = 2, duration_variation = 0.5))
    assert duration_move._calculate_speed_and_duration(10) == (0, 1)
    monkeypatch.setattr(move_module.random, "random", lambda: 0.9)
    monkeypatch.setattr(move_module.random, "gauss", lambda mean, standard_deviation: mean)
    assert speed_move._calculate_overshoot(0, 0, 100)[0:2] != (speed_move.x, speed_move.y)
    monkeypatch.setattr(move_module.random, "random", lambda: 0.1)
    assert speed_move._calculate_overshoot(0, 0, 100)[0:2] != (speed_move.x, speed_move.y)
    assert len(speed_move._calculate_phase_times(3, 1)) == 3
    assert len(speed_move._calculate_error_fractions(3)) == 3
    assert speed_move._calculate_phase_times(4, 1) is None
    assert speed_move._calculate_error_fractions(4) is None
    zero_duration_move = move_module._Move(1, 1, MousePhysics())
    zero_duration_move._execute_movement_phase(0, 0, 1, 1, 0, 1)
    zero_duration_move._execute_movement_phase(0, 0, 1, 1, 1e-7, 1)
    moved_positions = []
    phase_move = move_module._Move(1, 1, MousePhysics(minimum_speed = 1, maximum_speed = 10))
    monkeypatch.setattr(
        phase_move, "_generate_human_path", lambda x1, y1, x2, y2, steps, speed: [(1_000, 0)] * steps
    )
    monkeypatch.setattr(move_module, "_set_cursor_position", lambda x, y: moved_positions.append((x, y)))
    monkeypatch.setattr(move_module.random, "uniform", lambda *args: 0)
    monkeypatch.setattr(move_module.random, "random", lambda: 1)
    counter = itertools.count(0, 100)
    monkeypatch.setattr(move_module, "_get_active_time", lambda: next(counter))
    phase_move._execute_movement_phase(0, 0, 1, 1, 0.1, 100)
    assert moved_positions
    executed_phases = []
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (0, 0))
    monkeypatch.setattr(
        speed_move, "_execute_movement_phase", lambda *arguments: executed_phases.append(arguments)
    )
    monkeypatch.setattr(move_module.random, "uniform", lambda minimum, maximum: (minimum + maximum) / 2)
    counter = itertools.count(0, 100)
    monkeypatch.setattr(move_module, "_get_active_time", lambda: next(counter))
    speed_move._execute_readjustment_phases(1, 1, 1_500, 1, 100, 100)
    speed_move._execute_readjustment_phases(1, 1, 3_000, 0.01, 100, 100)
    assert executed_phases
    target_radius_move = move_module._Move(1, 1, MousePhysics(target_radius = 1))
    monkeypatch.setattr(target_radius_move, "_execute_movement_phase", lambda *args: None)
    target_radius_move._execute_readjustment_phases(1, 1, 100, 1, 0, 0)
    nonmatching_radius_move = move_module._Move(1, 1, MousePhysics(target_radius = 1))
    monkeypatch.setattr(nonmatching_radius_move, "_execute_movement_phase", lambda *args: None)
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (100, 100))
    counter = itertools.count(0, 100)
    monkeypatch.setattr(move_module, "_get_active_time", lambda: next(counter))
    nonmatching_radius_move._execute_readjustment_phases(1, 1, 1_500, 1, 0, 0)
    unpatched_path_move = move_module._Move(1, 1, MousePhysics())
    assert unpatched_path_move._generate_human_path(1, 1, 1, 1, 3, 10) == [(1, 1)] * 3
    no_tremor_move = move_module._Move(1, 1, MousePhysics(inconsistency = 0))
    assert no_tremor_move._calculate_tremor(0, 0, 1, 1, 1) == (0, 0)
    tremor_move = move_module._Move(1, 1, MousePhysics(inconsistency = 1))
    angles = iter([0, 100, 30, 30])
    monkeypatch.setattr(move_module.random, "uniform", lambda *args: 1)
    monkeypatch.setattr(move_module.random, "gauss", lambda *args: next(angles))
    assert tremor_move._calculate_tremor(0, 0, 1, 0, 1) != (0, 0)
    assert tremor_move._calculate_tremor(0, 0, 0, 0, 1) == (0, 0)

@pytest.mark.parametrize(
    "duration, speed, expected_steps",
    [(1, 1, 1_000), (0.05, 1, 90)],
    ids = ["configured-steps", "minimum-steps"]
)
def test_move_uses_configured_steps_and_minimum_steps(duration, speed, expected_steps, monkeypatch):
    generated_steps = []
    moved_positions = []
    action = move_module._Move(1, 0, MousePhysics())

    def generate_path(_initial_x, _initial_y, _final_x, _final_y, steps, _speed):
        generated_steps.append(steps)
        return [(1, 0)] * steps

    monkeypatch.setattr(action, "_generate_human_path", generate_path)
    monkeypatch.setattr(move_module, "_set_cursor_position", lambda x, y: moved_positions.append((x, y)))
    monkeypatch.setattr(move_module.random, "uniform", lambda *_arguments: 0)
    monkeypatch.setattr(move_module.random, "random", lambda: 1)
    monkeypatch.setattr(move_module, "_get_active_time", lambda: 0)
    monkeypatch.setattr(move_module.Timing, "wait", lambda *_arguments: None)
    action._execute_movement_phase(0, 0, duration * speed, 0, duration, speed)
    assert generated_steps == [expected_steps]
    assert len(moved_positions) == expected_steps



@pytest.mark.parametrize(
    "checkpoint_results, expected_phase_count",
    [([False], 0), ([True, False], 1)],
    ids = ["before-phase", "after-phase"]
)
def test_move_stops_when_a_task_checkpoint_fails(
    monkeypatch, active_task, checkpoint_results, expected_phase_count
):
    checkpoint_results = iter(checkpoint_results)
    active_task(SimpleNamespace(_checkpoint = lambda *_: next(checkpoint_results)))
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (0, 0))
    phases = []
    action = move_module._Move(10, 10, MousePhysics())
    monkeypatch.setattr(action, "_execute_movement_phase", lambda *args: phases.append(args))
    action._execute_readjustment_phases(1, 1, 100, 1, 10, 10)
    assert len(phases) == expected_phase_count

@pytest.mark.parametrize("stop_after_phase", (False, True), ids = ["before-phase", "after-phase"])
def test_move_stops_at_each_readjustment_stop_event_checkpoint(monkeypatch, stop_after_phase):
    stop_event = threading.Event()
    if not stop_after_phase: stop_event.set()
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (0, 0))
    phases = []
    action = move_module._Move(10, 10, MousePhysics())

    def execute_phase(*arguments):
        phases.append(arguments)
        if stop_after_phase: stop_event.set()

    monkeypatch.setattr(action, "_execute_movement_phase", execute_phase)
    action._execute_readjustment_phases(1, 1, 100, 1, 10, 10, stop_event)
    assert len(phases) == int(stop_after_phase)

def test_move_stops_before_the_next_step_when_cancelled(monkeypatch):
    stop_event = threading.Event()
    moved_positions = []
    action = move_module._Move(10, 0, MousePhysics())
    monkeypatch.setattr(action, "_generate_human_path", lambda *args: [(1, 0)] * 100)
    monkeypatch.setattr(move_module.random, "random", lambda: 1)

    def set_position(x, y):
        moved_positions.append((x, y))
        stop_event.set()

    clock_values = iter((0, 1))
    monkeypatch.setattr(move_module, "_get_active_time", lambda: next(clock_values))
    monkeypatch.setattr(move_module, "_set_cursor_position", set_position)
    action._execute_movement_phase(0, 0, 10, 0, 0.1, 100, stop_event)
    assert len(moved_positions) == 1

@pytest.mark.parametrize("signal_name", ["stop_event", "kill_switch"])
def test_move_stops_during_wait_when_cancelled(signal_name, monkeypatch):
    _KILL_SWITCH_EVENT.clear()
    stop_event = threading.Event()
    moved_positions = []
    wait_durations = []
    move_action = move_module._Move(100, 100, MousePhysics())
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (0, 0))
    monkeypatch.setattr(
        move_action,
        "_generate_human_path",
        lambda x1, y1, x2, y2, steps, speed: [(step, 0) for step in range(steps)]
    )
    monkeypatch.setattr(move_module, "_set_cursor_position", lambda x, y: moved_positions.append((x, y)))
    monkeypatch.setattr(move_module, "_get_active_time", lambda: 0)

    def activate_cancellation(timing, duration):
        wait_durations.append(duration)
        stop_event.set() if signal_name == "stop_event" else _KILL_SWITCH_EVENT.set()

    monkeypatch.setattr(move_module.Timing, "wait", activate_cancellation)
    try: move_action._execute_movement_phase(0, 0, 10, 10, 0.1, 100, stop_event)
    finally: _KILL_SWITCH_EVENT.clear()
    assert len(wait_durations) == 1
    assert len(moved_positions) == 1
    stop_event.clear()
    moved_phases = []
    monkeypatch.setattr(move_action, "_execute_movement_phase", lambda *args: moved_phases.append(args))
    wait_durations.clear()
    monkeypatch.setattr(
        move_module.Timing, "wait", lambda timing, duration: activate_cancellation(timing, duration)
    )
    try: move_action._execute_readjustment_phases(1, 1, 1_500, 1, 100, 100, stop_event)
    finally: _KILL_SWITCH_EVENT.clear()
    assert len(wait_durations) == 1
    assert len(moved_phases) == 1

def test_click_performs_every_hold_and_release_for_a_multi_click(monkeypatch, fake_mouse):
    calls = []
    fake_mouse.set_position(0, 0)
    monkeypatch.setattr(hold_click_module, "_mouse_down", lambda button: calls.append(("DOWN", button)))
    monkeypatch.setattr(release_click_module, "_mouse_up", lambda button: calls.append(("UP", button)))
    _Click(0, 0, button = "right", clicks = 3, physics = MousePhysics()).execute()
    assert calls == [("DOWN", "right"), ("UP", "right")] * 3

@pytest.mark.parametrize(
    "action_callback, button, expected_clicks",
    [
        (lambda mouse: mouse.double_click(0, 0), "left", 2),
        (lambda mouse: mouse.right_click(0, 0), "right", 1),
        (lambda mouse: mouse.middle_click(0, 0), "middle", 1)
    ]
)
def test_click_variant_facades_use_the_right_button_and_click_count(
    action_callback, button, expected_clicks, monkeypatch, fake_mouse
):
    down_calls = []
    monkeypatch.setattr(
        hold_click_module, "_mouse_down", lambda button_name: down_calls.append(button_name)
    )
    monkeypatch.setattr(release_click_module, "_mouse_up", lambda button_name: None)
    action_callback(Mouse())
    assert down_calls == [button] * expected_clicks

def test_hold_click_then_release_click_facades(monkeypatch, fake_mouse):
    recorded_calls = []
    monkeypatch.setattr(
        hold_click_module, "_mouse_down", lambda button: recorded_calls.append(("DOWN", button))
    )
    monkeypatch.setattr(
        release_click_module, "_mouse_up", lambda button: recorded_calls.append(("UP", button))
    )
    mouse = Mouse()
    mouse.hold_click(0, 0, button = "left")
    mouse.release_click(button = "left")
    assert recorded_calls == [("DOWN", "left"), ("UP", "left")]

def test_click_always_releases_even_if_interrupted_mid_sequence(monkeypatch):
    calls = []

    class Interrupted(Exception): pass

    def down_then_interrupt(button):
        calls.append(("DOWN", button))
        raise Interrupted()

    monkeypatch.setattr(hold_click_module, "_mouse_down", down_then_interrupt)
    monkeypatch.setattr(release_click_module, "_mouse_up", lambda button: calls.append(("UP", button)))
    with pytest.raises(Interrupted):
        _Click(button = "left", clicks = 1, physics = MousePhysics()).execute()
    assert ("UP", "left") in calls

def test_zero_clicks_do_nothing(monkeypatch):
    def fail_if_called(self): pytest.fail("A zero-click action should not perform any mouse operations.")

    monkeypatch.setattr(_Click, "_move_if_needed", fail_if_called)
    monkeypatch.setattr(hold_click_module._HoldClick, "execute", fail_if_called)
    monkeypatch.setattr(release_click_module._ReleaseClick, "execute", fail_if_called)
    _Click(0, 0, button = "left", clicks = 0, physics = MousePhysics()).execute()

@given(clicks = strategies.integers(min_value = -10, max_value = -1))
def test_click_rejects_a_negative_click_count(clicks):
    with pytest.raises(ValueError):
        _Click(0, 0, button = "left", clicks = clicks, physics = MousePhysics())

def test_drag_and_drop_always_releases_even_if_interrupted_mid_drag(monkeypatch):
    calls = []

    class Interrupted(Exception): pass

    def move_that_interrupts(self, stop_event = None):
        calls.append("MOVE")
        if calls.count("MOVE") == 3: raise Interrupted()

    monkeypatch.setattr(hold_click_module, "_mouse_down", lambda button: calls.append(("DOWN", button)))
    monkeypatch.setattr(release_click_module, "_mouse_up", lambda button: calls.append(("UP", button)))
    monkeypatch.setattr(_Move, "execute", move_that_interrupts)
    with pytest.raises(Interrupted):
        _DragAndDrop(0, 0, 500, 500, button = "left", physics = MousePhysics()).execute()
    assert ("UP", "left") in calls

@pytest.mark.parametrize(
    "stop_on_move, expected_events",
    [(1, []), (2, ["hold", "release"])],
    ids = ["before-press", "after-drag"]
)
def test_drag_and_drop_stops_at_each_move_checkpoint(monkeypatch, stop_on_move, expected_events):
    events = []
    move_count = 0
    stop_event = threading.Event()

    class FakeTiming:
        def wait(self, duration): events.append(("wait", duration))

    def move(self, stop_event = None):
        nonlocal move_count
        move_count += 1
        if move_count == stop_on_move and stop_event is not None: stop_event.set()

    monkeypatch.setattr(drag_module, "Timing", FakeTiming)
    monkeypatch.setattr(_Move, "execute", move)
    monkeypatch.setattr(
        drag_module,
        "_HoldClick",
        lambda *_arguments: SimpleNamespace(execute = lambda: events.append("hold"))
    )
    monkeypatch.setattr(
        drag_module,
        "_ReleaseClick",
        lambda *_arguments: SimpleNamespace(execute = lambda: events.append("release"))
    )
    _DragAndDrop(0, 0, 10, 10, physics = MousePhysics()).execute(stop_event)
    assert [event for event in events if isinstance(event, str)] == expected_events

def test_click_drag_and_scroll_variation_paths(monkeypatch):
    timing = FakeTiming()
    events = []
    monkeypatch.setattr(
        base_click_module,
        "_Move",
        lambda *arguments, **keyword_arguments: _create_mock_action(
            lambda: events.append(("move", arguments, keyword_arguments))
        )
    )
    for module in (base_click_module, click_module, hold_click_module, drag_module, scroll_module):
        monkeypatch.setattr(module, "Timing", lambda: timing)
    monkeypatch.setattr(base_click_module, "_apply_variation", lambda *_arguments: 0)

    class ConcreteBaseClick(base_click_module._BaseClick):
        def execute(self): pass

    ConcreteBaseClick(
        1, 2, physics = MousePhysics(click_delay = 1, click_delay_variation = 1)
    )._move_if_needed()
    assert events[0][0] == "move"
    assert timing.waits[-1] == 0
    clicks = []
    monkeypatch.setattr(click_module, "_apply_variation", lambda *_arguments: 0)
    for name, action in (("_HoldClick", "hold"), ("_ReleaseClick", "release")):
        monkeypatch.setattr(
            click_module,
            name,
            lambda *arguments, action = action, **keyword_arguments: _create_mock_action(
                lambda: clicks.append(action)
            )
        )
    click_module._Click(
        clicks = 2, physics = MousePhysics(click_duration = 1, click_duration_variation = 1)
    ).execute()
    assert clicks == ["hold", "release", "hold", "release"]
    assert timing.waits[-1] == 0
    holds = []
    monkeypatch.setattr(hold_click_module, "_apply_variation", lambda *_arguments: 0)
    monkeypatch.setattr(hold_click_module, "_mouse_down", holds.append)
    hold_click_module._HoldClick(
        physics = MousePhysics(click_duration = 1, click_duration_variation = 1)
    ).execute()
    assert holds == ["left"]
    assert timing.waits[-1] == 0
    drag_events = []
    for name, action in (("_Move", "move"), ("_HoldClick", "hold"), ("_ReleaseClick", "release")):
        monkeypatch.setattr(
            drag_module,
            name,
            lambda *arguments, action = action: _create_mock_action(lambda: drag_events.append(action))
        )
    drag_module._DragAndDrop(1, 2, 3, 4).execute()
    assert drag_events == ["move", "hold", "move", "release"]
    scroll_events = []
    monkeypatch.setattr(
        scroll_module, "_scroll", lambda amount, direction: scroll_events.append((amount, direction))
    )
    monkeypatch.setattr(scroll_module, "_apply_variation", lambda value, variation: value)
    scroll_module._Scroll(
        2,
        physics = MousePhysics(
            scroll_duration = 1, scroll_duration_variation = 1, scroll_pause_variation = 1
        )
    ).execute()
    scroll_module._Scroll(
        2, physics = MousePhysics(scroll_speed = 2, scroll_speed_variation = 1, scroll_pause_variation = 1)
    ).execute()
    assert scroll_events == [(1, "down"), (1, "down"), (1, "down"), (1, "down")]

def test_drag_and_drop_accepts_buttons_in_any_case():
    assert _DragAndDrop(0, 0, 1, 1, button = "LEFT").button == "left"

def test_scroll_stops_sending_steps_when_cancelled(monkeypatch):
    stop_event = threading.Event()
    sent_steps = []

    def scroll(amount, direction):
        sent_steps.append(amount)
        if len(sent_steps) == 2: stop_event.set()

    monkeypatch.setattr(scroll_module, "_scroll", scroll)
    monkeypatch.setattr(scroll_module, "Timing", FakeTiming)
    physics = MousePhysics(scroll_speed = 1_000, scroll_step = 100)
    _Scroll(amount = 100_000, physics = physics).execute(stop_event = stop_event)
    assert sent_steps == [100, 100]

@given(amount = strategies.integers(min_value = 1, max_value = 500))
def test_scroll_instant_path_sends_the_whole_amount_in_one_call(amount, monkeypatch):
    calls = []
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: calls.append(amount))
    _Scroll(amount = amount, direction = "down", physics = MousePhysics()).execute()
    assert calls == [amount]

@given(
    amount = strategies.integers(min_value = 10, max_value = 200),
    step = strategies.integers(min_value = 1, max_value = 20),
    use_duration = strategies.booleans()
)
@settings(deadline = None)
def test_scroll_animated_path_sends_the_full_amount_across_several_calls(
    amount, step, use_duration, monkeypatch
):
    calls = []
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: calls.append(amount))
    monkeypatch.setattr(scroll_module.Timing, "wait", lambda self, duration: None)
    physics = MousePhysics(
        scroll_step = step,
        scroll_duration = 1 if use_duration else 0,
        scroll_speed = 0 if use_duration else 50
    )
    _Scroll(amount = amount, direction = "up", physics = physics).execute()
    assert sum(calls) == amount
    assert all(call <= step for call in calls)

def test_scroll_zero_amount_never_calls_the_backend(monkeypatch):
    monkeypatch.setattr(scroll_module, "_scroll", lambda *a, **k: pytest.fail("should not scroll at all"))
    _Scroll(amount = 0, direction = "down", physics = MousePhysics()).execute()

def test_scroll_until_runs_and_cleans_up_for_all_exit_conditions(monkeypatch, run_until_environment):
    recorded_scrolls = []
    set_fake_clock(monkeypatch, [0, 0])
    monkeypatch.setattr(
        scroll_until_module,
        "_Scroll",
        lambda *arguments: _create_mock_action(lambda: recorded_scrolls.append(arguments))
    )
    action = scroll_until_module._ScrollUntil(lambda: False, amount = 1, timeout = 1)
    assert action.execute() is False
    assert recorded_scrolls[0][0] == 1
    assert run_until_environment.threads[-1].joined is True
    assert scroll_until_module._ScrollUntil(lambda: True, amount = 1, timeout = 1).execute() is True
    stopped = threading.Event()
    stopped.set()
    assert scroll_until_module._ScrollUntil(
        lambda: False, amount = 1, timeout = 1
    ).execute(stopped) is False
    conditions = iter([False, True])
    run_until_environment.use_threads(WaitingThread)
    set_fake_clock(monkeypatch, [0, 0, 0])
    assert scroll_until_module._ScrollUntil(
        lambda: next(conditions), amount = 1, timeout = 1
    ).execute() is True
    assert run_until_environment.timing.waits[-1] == 0.1
    set_fake_clock(monkeypatch, [0, 2])
    assert scroll_until_module._ScrollUntil(lambda: False, amount = 1, timeout = 1).execute() is False

def test_scroll_until_stops_scrolling_when_a_task_checkpoint_fails(
    monkeypatch, active_task, run_until_environment
):
    checkpoint_calls = []
    active_task(SimpleNamespace(_checkpoint = lambda *_: checkpoint_calls.append(True) or False))
    monkeypatch.setattr(scroll_until_module, "_Scroll", lambda *_arguments: pytest.fail("must not scroll"))
    set_fake_clock(monkeypatch, [0])
    assert scroll_until_module._ScrollUntil(lambda: False, amount = 1).execute() is False
    assert len(checkpoint_calls) == 2

def test_scroll_until_waits_after_the_condition_is_met(monkeypatch, run_until_environment):
    events = []

    class FakeWait:
        def __init__(self, duration): self.duration = duration

        def execute(self, stop_event = None): events.append(("waited", self.duration))

    set_fake_clock(monkeypatch, [0, 0])
    monkeypatch.setattr(run_until_module, "_Wait", FakeWait)
    monkeypatch.setattr(
        scroll_until_module,
        "_Scroll",
        lambda *_arguments: _create_mock_action(lambda: events.append("scrolled"))
    )
    action = scroll_until_module._ScrollUntil(lambda: True, amount = 1, timeout = 1, additional_wait = 0.5)
    assert action.execute() is True
    assert events == ["scrolled", ("waited", 0.5)]
    events.clear()
    set_fake_clock(monkeypatch, [0, 2])
    action = scroll_until_module._ScrollUntil(
        lambda: False, amount = 1, timeout = 1, additional_wait = 0.5
    )
    assert action.execute() is False
    assert events == ["scrolled"]

def test_scroll_until_rejects_negative_additional_wait():
    with pytest.raises(ValueError, match = "Additional wait cannot be negative"):
        _ScrollUntil(lambda: False, additional_wait = -1)

def test_scroll_until_rejects_a_negative_amount():
    with pytest.raises(ValueError, match = "Scroll amount cannot be negative"):
        _ScrollUntil(lambda: False, amount = -1)

def test_scroll_until_with_a_zero_amount_checks_the_condition_once_without_scrolling(
    monkeypatch, run_until_environment
):
    condition_checks = []
    monkeypatch.setattr(scroll_until_module, "_Scroll", lambda *_arguments: pytest.fail("must not scroll"))
    set_fake_clock(monkeypatch, [0])
    action = _ScrollUntil(lambda: condition_checks.append(True) and False, amount = 0, timeout = 10)
    assert action.execute() is False
    assert condition_checks == [True]
    assert run_until_environment.timing.waits == []

@pytest.mark.parametrize(
    "amount, expected_steps",
    [(250, [100, 100, 50]), (0, []), (None, [100] * 5)],
    ids = ["limited", "none", "unlimited"]
)
def test_scroll_until_scrolls_the_amount_or_without_limit(amount, expected_steps, monkeypatch):
    background_stop_event = threading.Event()
    scrolled_steps = []

    def scroll(step, direction, physics):
        scrolled_steps.append(step)
        if len(scrolled_steps) == 5: background_stop_event.set()
        return _create_mock_action(lambda: None)

    monkeypatch.setattr(scroll_until_module, "_Scroll", scroll)
    action = _ScrollUntil(lambda: False, amount = amount, physics = MousePhysics(scroll_step = 100))
    action._run_in_background(background_stop_event)
    assert scrolled_steps == expected_steps

def test_scroll_until_result_is_retrievable_through_the_facade(monkeypatch):
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: None)
    mouse = Mouse()
    returned = mouse.scroll_until(condition_function = lambda: True, timeout = 1, poll_interval = 0.01)
    assert returned is mouse
    assert mouse.result is True
    assert not hasattr(mouse, "last_result")

def test_asynchronous_scroll_until_result_is_on_the_task(monkeypatch):
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: None)
    mouse = Mouse()
    task = Scheduler().once(
        lambda: mouse.scroll_until(
            condition_function = lambda: True, timeout = 1, poll_interval = 0.01
        ).result
    )
    task.wait()
    assert task.result is True
    assert mouse.result is True
    assert not hasattr(task, "last_result")

def test_scroll_until_stops_its_background_thread_if_interrupted(monkeypatch):
    scroll_calls = []
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: scroll_calls.append(1))

    class Interrupted(Exception): pass

    def flaky_condition():
        if len(scroll_calls) > 3: raise Interrupted()
        return False

    action = _ScrollUntil(
        condition_function = flaky_condition, direction = "down",
        timeout = None, poll_interval = 0.01, physics = MousePhysics(scroll_step = 1)
    )
    with pytest.raises(Interrupted): action.execute()
    calls_right_after = len(scroll_calls)
    time.sleep(0.3)
    assert len(scroll_calls) == calls_right_after

@given(
    start_x = strategies.integers(500, 1_500),
    start_y = strategies.integers(500, 1_000),
    region = strategies.tuples(
        strategies.just(100), strategies.just(100), strategies.just(1_900), strategies.just(1_000)
    )
)
@settings(deadline = None)
def test_wander_stays_within_bounds(start_x, start_y, region, fake_mouse, monkeypatch):
    fake_mouse.set_position(start_x, start_y)
    clock = iter(step * 0.01 for step in range(1_000))
    monkeypatch.setattr(wander_module, "_get_active_time", lambda: next(clock))

    def mock_move_execute(self, stop_event = None):
        fake_mouse.set_position(self.x, self.y)
        assert region[0] <= self.x <= region[2]
        assert region[1] <= self.y <= region[3]

    monkeypatch.setattr(_Move, "execute", mock_move_execute)
    _wander._Wander(duration = 1, region = region).execute()

def test_wander_does_nothing_for_a_zero_duration_or_a_stop_request(wander_environment):
    wander_module._Wander(0).execute()
    stop_event = threading.Event()
    stop_event.set()
    wander_module._Wander(1, region = (0, 0, 10, 10)).execute(stop_event)
    assert wander_environment.moves == []

def test_wander_uses_the_work_area_below_its_top_margin_by_default(wander_environment):
    wander = wander_module._Wander(1, physics = MousePhysics(wander_delay = 1))
    wander.execute()
    assert wander.region == (0, 10, 100, 100)
    assert wander_environment.moves == [(10, 20)]

def test_wander_spreads_the_duration_across_its_maximum_steps(wander_environment):
    physics = MousePhysics(duration = 0.5, duration_variation = 0.5, wander_distance_ratio = 1)
    wander_module._Wander(2, region = (0, 0, 10, 10), maximum_steps = 1, physics = physics).execute()
    assert wander_environment.moves == [(10, 20)]
    assert wander_environment.timing.waits == [pytest.approx(1.25)]

def test_wander_uses_its_physics_delay_without_a_finite_duration(wander_environment):
    physics = MousePhysics(wander_delay = 0.5)
    wander_module._Wander(
        math.inf, region = (0, 0, 10, 10), maximum_steps = 3, physics = physics
    ).execute()
    assert wander_environment.moves == [(10, 20)] * 3
    assert wander_environment.timing.waits == [0.5] * 3

def test_wander_waits_out_the_remaining_time_when_a_move_does_not_fit(wander_environment):
    wander_module._Wander(0.1, region = (0, 0, 10, 10), physics = MousePhysics(duration = 1)).execute()
    assert wander_environment.moves == []
    assert wander_environment.timing.waits == [pytest.approx(0.1)]

def test_wander_stops_when_a_task_checkpoint_fails(active_task, wander_environment):
    active_task(SimpleNamespace(_checkpoint = lambda *_: False))
    wander_module._Wander(1, region = (0, 0, 10, 10)).execute()
    assert wander_environment.moves == []

def test_wander_waits_through_the_active_task(monkeypatch, active_task):
    waits = []
    active_task(SimpleNamespace(
        _checkpoint = lambda *_: True,
        _wait_with_pause = lambda duration, stop_event = None: waits.append((duration, stop_event))
    ))
    monkeypatch.setattr(wander_module, "_get_active_time", lambda: 0)
    wander_module._Wander(0.1, region = (0, 0, 10, 10), physics = MousePhysics(duration = 1)).execute()
    assert waits == [(0.1, None)]



def test_wander_until_starts_the_inner_action_and_resolves_every_exit(monkeypatch, run_until_environment):
    recorded_runs = []
    set_fake_clock(monkeypatch, [0, 0])
    monkeypatch.setattr(
        wander_until_module,
        "_Wander",
        lambda *arguments: _create_mock_action(lambda: recorded_runs.append(arguments))
    )
    assert wander_until_module._WanderUntil(lambda: False, timeout = 1).execute() is False
    assert recorded_runs[-1][0] == 1
    assert run_until_environment.threads[-1].joined is True
    assert wander_until_module._WanderUntil(lambda: False).execute() is False
    assert recorded_runs[-1][0] == math.inf
    assert wander_until_module._WanderUntil(lambda: True, timeout = 1).execute() is True
    stopped = threading.Event()
    stopped.set()
    assert wander_until_module._WanderUntil(lambda: False, timeout = 1).execute(stopped) is False
    conditions = iter([False, True])
    run_until_environment.use_threads(WaitingThread)
    set_fake_clock(monkeypatch, [0, 0, 0])
    assert wander_until_module._WanderUntil(lambda: next(conditions), timeout = 1).execute() is True
    assert run_until_environment.timing.waits[-1] == 0.1
    set_fake_clock(monkeypatch, [0, 2])
    assert wander_until_module._WanderUntil(lambda: False, timeout = 1).execute() is False

def test_wander_until_stops_when_a_task_checkpoint_fails(monkeypatch, active_task, run_until_environment):
    active_task(SimpleNamespace(_checkpoint = lambda *_: False))
    monkeypatch.setattr(
        wander_until_module, "_Wander", lambda *_arguments: SimpleNamespace(execute = lambda **_: None)
    )
    set_fake_clock(monkeypatch, [0])
    assert wander_until_module._WanderUntil(lambda: False).execute() is False

def test_wander_until_rejects_a_poll_interval_that_is_not_positive():
    with pytest.raises(ValueError, match = "Poll interval must be greater than 0"):
        _WanderUntil(lambda: False, poll_interval = 0)

def test_wander_until_rejects_negative_additional_wait():
    with pytest.raises(ValueError, match = "Additional wait cannot be negative"):
        _WanderUntil(lambda: False, additional_wait = -1)

def test_wander_until_stops_its_background_thread_if_interrupted(monkeypatch, fake_mouse):
    move_calls = []
    monkeypatch.setattr(_Move, "execute", lambda self, stop_event = None: move_calls.append(1))

    class Interrupted(Exception): pass

    def flaky_condition():
        if len(move_calls) > 3: raise Interrupted()
        return False

    action = _WanderUntil(
        condition_function = flaky_condition,
        region = (0, 0, 1_920, 1_080),
        timeout = None, poll_interval = 0.01,
        physics = MousePhysics(speed = 2_000)
    )
    with pytest.raises(Interrupted): action.execute()
    calls_right_after = len(move_calls)
    time.sleep(0.3)
    assert len(move_calls) == calls_right_after

def _create_mock_action(callback):
    return SimpleNamespace(execute = lambda *arguments, **keyword_arguments: callback())