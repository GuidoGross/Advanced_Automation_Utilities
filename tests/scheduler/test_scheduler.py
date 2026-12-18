from advanced_automation_utilities import (
    Keyboard, KeyboardPhysics, Mouse, MousePhysics, Scheduler, Timing, lock
)
from advanced_automation_utilities.scheduler._scheduler_action import _SchedulerAction
from advanced_automation_utilities.scheduler._once import _Once
from advanced_automation_utilities.scheduler._every import _Every
from advanced_automation_utilities.task import _ACTIVE_TASK
from advanced_automation_utilities._kill_switch_event import (
    KILL_SWITCH_EVENT, _asynchronous_raise, trigger_kill_switch
)
from advanced_automation_utilities.exceptions import KillSwitchTriggered
from advanced_automation_utilities.types import Controller, Task
import advanced_automation_utilities
import advanced_automation_utilities.scheduler.scheduler as scheduler_module
import advanced_automation_utilities.mouse._move as move_module
import advanced_automation_utilities.mouse._hold_click as hold_click_module
import advanced_automation_utilities.mouse._release_click as release_click_module
import advanced_automation_utilities.mouse._scroll as scroll_module
import advanced_automation_utilities.mouse._wander as wander_module
import advanced_automation_utilities.keyboard._hold_key as hold_key_module
import advanced_automation_utilities.keyboard._release_key as release_key_module
import advanced_automation_utilities.keyboard._write as write_module
import advanced_automation_utilities.task as task_module
import advanced_automation_utilities.controller as controller_module
import advanced_automation_utilities._kill_switch_event as kill_switch_module
import advanced_automation_utilities.presets as presets_module
import advanced_automation_utilities.exceptions as exceptions_module
import advanced_automation_utilities.types as types_module
from hypothesis.stateful import RuleBasedStateMachine, rule, invariant
from hypothesis import settings
from types import SimpleNamespace
from typing import Any, cast
import time
import pytest
import threading

def test_public_type_exports_are_grouped_in_types_module():
    expected_types = {
        "MouseButton",
        "ScrollDirection",
        "ColorFormat",
        "PixelColor",
        "SystemSound",
        "IntervalMode",
        "Controller",
        "Task"
    }
    assert set(types_module.__all__) == expected_types
    assert all(hasattr(types_module, name) for name in expected_types)
    assert all(not hasattr(advanced_automation_utilities, name) for name in expected_types)

def test_controller_is_public_and_is_a_base_class():
    assert Controller is types_module.Controller
    assert Controller is controller_module.Controller
    assert "Controller" not in advanced_automation_utilities.__all__
    assert not hasattr(advanced_automation_utilities, "Controller")
    assert isinstance(Mouse(), Controller)

class _Controller1(Controller): pass

class _Controller2(Controller): pass

class SchedulerStateMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.scheduler = Scheduler()
        self.tasks = []

    @rule()
    def schedule_once_task(self):
        task = self.scheduler.once(lambda: time.sleep(0.01), delay = 0.01)
        self.tasks.append(task)

    @rule()
    def schedule_every_task(self):
        task = self.scheduler.every(0.02, lambda: None)
        self.tasks.append(task)

    @rule()
    def pause_a_task(self):
        if self.tasks: self.tasks[-1].pause()

    @rule()
    def resume_a_task(self):
        if self.tasks: self.tasks[-1].resume()

    @rule()
    def cancel_a_task(self):
        if self.tasks: self.tasks[-1].cancel()

    @rule()
    def trigger_kill_switch(self):
        trigger_kill_switch()
        KILL_SWITCH_EVENT.clear()

    @invariant()
    def test_cancelled_tasks_never_stay_stuck_paused(self):
        for task in self.tasks:
            if task._cancelled: assert not task.is_paused

    def teardown(self):
        trigger_kill_switch()
        try:
            self.scheduler.cancel(wait = True, timeout = 2)
            for task in self.tasks:
                assert task._done_event.wait(timeout = 2)
                try: task.wait()
                except KillSwitchTriggered: pass
        finally: KILL_SWITCH_EVENT.clear()

@pytest.fixture(autouse = True)
def _reset_kill_switch_event():
    KILL_SWITCH_EVENT.clear()
    yield
    KILL_SWITCH_EVENT.clear()

def test_scheduled_task_is_public_and_supports_isinstance():
    task = Scheduler().once(lambda: None)
    assert isinstance(task, Task)
    assert Task is types_module.Task
    assert Task is task_module.Task
    assert "Task" not in advanced_automation_utilities.__all__
    assert not hasattr(advanced_automation_utilities, "Task")
    assert task.wait(timeout = 2) is True

def test_exceptions_and_presets_are_exported_from_dedicated_modules():
    expected_exceptions = {"WindowNotFoundError", "KillSwitchTriggered"}
    expected_presets = {
        "MOUSE_SLOW", "MOUSE_NORMAL", "MOUSE_FAST",
        "KEYBOARD_SLOW", "KEYBOARD_NORMAL", "KEYBOARD_FAST"
    }
    assert set(exceptions_module.__all__) == expected_exceptions
    assert set(presets_module.__all__) == expected_presets
    assert all(hasattr(exceptions_module, name) for name in expected_exceptions)
    assert all(hasattr(presets_module, name) for name in expected_presets)
    assert all(
        not hasattr(advanced_automation_utilities, name)
        for name in expected_exceptions | expected_presets
    )
    assert all(
        not hasattr(advanced_automation_utilities.mouse, name)
        for name in {"MOUSE_SLOW", "MOUSE_NORMAL", "MOUSE_FAST"}
    )
    assert all(
        not hasattr(advanced_automation_utilities.keyboard, name)
        for name in {"KEYBOARD_SLOW", "KEYBOARD_NORMAL", "KEYBOARD_FAST"}
    )

TestSchedulerStateMachine = SchedulerStateMachine.TestCase
TestSchedulerStateMachine.settings = settings(deadline = None, stateful_step_count = 15)

def test_scheduler_facade_delegates_to_actions(monkeypatch):
    calls = []

    def make_action(name):
        return lambda *arguments, **keyword_arguments: SimpleNamespace(
            execute = lambda: calls.append((name, arguments, keyword_arguments)) or name
        )

    for attribute, action_name in (("_Once", "once"), ("_Every", "every"), ("_Pause", "pause"), ("_Resume", "resume"), ("_Wait", "wait"), ("_Cancel", "cancel")):
        monkeypatch.setattr(scheduler_module, attribute, make_action(action_name))
    scheduler = scheduler_module.Scheduler()
    callback = lambda: None
    assert scheduler.once(callback, delay = 1) == "once"
    assert scheduler.every(2, callback, delay = 0.5, times = 3, interval_mode = "from_start") == "every"
    scheduler.pause()
    scheduler.resume()
    assert scheduler.wait(timeout = 2) == "wait"
    scheduler.cancel(wait = True, timeout = 3)
    assert [name for name, _, _ in calls] == ["once", "every", "pause", "resume", "wait", "cancel"]
    assert calls[0][2]["delay"] == 1
    assert calls[1][2]["interval"] == 2
    assert calls[1][2]["interval_mode"] == "from_start"
    assert calls[1][2]["times"] == 3
    assert calls[4][2]["timeout"] == 2
    assert calls[5][2]["wait"] is True and calls[5][2]["timeout"] == 3

def test_once_runs_asynchronously_and_stores_return_value():
    scheduler = Scheduler()
    started = threading.Event()
    release = threading.Event()
    observed_threads = []

    def work():
        observed_threads.append(threading.current_thread())
        started.set()
        assert release.wait(timeout = 2)
        return 42

    task = scheduler.once(work)
    try:
        assert started.wait(timeout = 2)
        assert not task.is_done
        assert not hasattr(task, "results")
        assert not hasattr(task, "last_result")
    finally: release.set()
    assert task.wait(timeout = 2) is True
    assert task.is_done
    assert task.result == 42
    assert observed_threads[0].name.startswith("scheduler_thread_")

def test_once_respects_delay_and_cancels_before_execution():
    scheduler = Scheduler()
    ran = []
    start_time = time.perf_counter()
    delayed_task = scheduler.once(lambda: ran.append(time.perf_counter()), delay = 0.08)
    assert delayed_task.wait(timeout = 2) is True
    assert len(ran) == 1
    assert ran[0] - start_time >= 0.06
    skipped = []
    cancelled_task = scheduler.once(lambda: skipped.append(True), delay = 5)
    cancelled_task.cancel()
    assert cancelled_task.wait(timeout = 2) is True
    assert skipped == []

def test_once_validation_exceptions_and_timeout():
    scheduler = Scheduler()
    with pytest.raises(TypeError, match = "callable"): scheduler.once(cast(Any, None))
    with pytest.raises(ValueError, match = "Delay cannot be negative"):
        scheduler.once(lambda: None, delay = -0.1)
    with pytest.raises(ValueError, match = "(?i)timeout"): Task().wait(timeout = -1)
    release = threading.Event()
    slow_task = scheduler.once(lambda: release.wait())
    assert slow_task.wait(timeout = 0.01) is False
    release.set()
    assert slow_task.wait(timeout = 2) is True
    failing_task = scheduler.once(lambda: (_ for _ in ()).throw(ValueError("failure")))
    with pytest.raises(ValueError, match = "failure"): failing_task.wait(timeout = 2)
    assert failing_task.is_done

    def raise_keyboard_interrupt(): raise KeyboardInterrupt

    interrupt_task = scheduler.once(raise_keyboard_interrupt)
    with pytest.raises(KeyboardInterrupt): interrupt_task.wait(timeout = 2)
    assert interrupt_task.is_done
    missing_fn_task = Task()
    _Once(lambda: None, tasks = scheduler._tasks, tasks_lock = scheduler._lock)._run(missing_fn_task)
    with pytest.raises(RuntimeError, match = "must have a function"): missing_fn_task.wait(timeout = 2)

def test_cooperative_cancellation_and_pause_inside_controller_and_timing_actions(monkeypatch):
    scheduler = Scheduler()
    action_started = threading.Event()
    action_stopped = threading.Event()
    later_ran = []
    controller = _Controller1()

    class WaitForStop:
        def execute(self, stop_event = None):
            assert stop_event is not None
            action_started.set()
            assert stop_event.wait(timeout = 2)
            action_stopped.set()

    def sequence():
        controller._execute_action(WaitForStop())
        controller._execute_action(SimpleNamespace(execute = lambda: later_ran.append(True)))

    task = scheduler.once(sequence)
    assert action_started.wait(timeout = 2)
    task.cancel()
    assert task.wait(timeout = 2) is True
    assert action_stopped.is_set()
    assert later_ran == []
    wait_until_task = scheduler.once(
        lambda: Timing().wait_until(lambda: False, timeout = None, poll_interval = 0.01)
    )
    time.sleep(0.04)
    wait_until_task.cancel()
    assert wait_until_task.wait(timeout = 2) is True
    assert wait_until_task.result is False
    monkeypatch.setattr(scroll_module, "_scroll", lambda amount, direction: None)
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (100, 100))
    monkeypatch.setattr(move_module, "_set_cursor_position", lambda x, y: None)
    scroll_task = scheduler.once(lambda: Mouse().scroll_until(lambda: False, poll_interval = 0.01).result)
    time.sleep(0.05)
    scroll_task.pause()
    assert scroll_task.is_paused
    scroll_task.resume()
    scroll_task.cancel()
    assert scroll_task.wait(timeout = 2) is True
    typed = []
    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda character: None)
    monkeypatch.setattr(
        write_module, "_send_unicode_key_down", lambda character: typed.append(("down", character))
    )
    monkeypatch.setattr(
        write_module, "_send_unicode_key_up", lambda character: typed.append(("up", character))
    )
    keyboard = Keyboard()
    write_task = scheduler.once(lambda: keyboard.write("abcdefghij", use_unicode = True))
    time.sleep(0.02)
    write_task.cancel()
    assert write_task.wait(timeout = 2) is True
    assert _ACTIVE_TASK.get() is None

def test_cooperative_pause_and_cancel_in_mouse_and_keyboard_subactions(monkeypatch):
    scheduler = Scheduler()
    monkeypatch.setattr(move_module, "_get_cursor_position", lambda: (0, 0))
    monkeypatch.setattr(move_module, "_set_cursor_position", lambda x, y: None)
    monkeypatch.setattr(hold_click_module, "_mouse_down", lambda button: None)
    monkeypatch.setattr(release_click_module, "_mouse_up", lambda button: None)
    monkeypatch.setattr(hold_key_module, "_send_key", lambda *args, **kwargs: None)
    monkeypatch.setattr(release_key_module, "_send_key", lambda *args, **kwargs: None)
    mouse = Mouse(MousePhysics(click_duration = 0.05))
    click_task = scheduler.once(lambda: mouse.click(clicks = 5))
    time.sleep(0.03)
    click_task.cancel()
    assert click_task.wait(timeout = 2) is True
    drag_mouse = Mouse(MousePhysics(duration = 0.05))
    drag_task = scheduler.once(lambda: drag_mouse.drag_and_drop(0, 0, 200, 200))
    time.sleep(0.02)
    drag_task.cancel()
    assert drag_task.wait(timeout = 2) is True
    move_physics = MousePhysics(duration = 0.08, inconsistency = 1, readjustment_duration_ratio = 0.5)
    move_mouse = Mouse(move_physics)
    move_task = scheduler.once(lambda: move_mouse.move(300, 300))
    time.sleep(0.02)
    move_task.pause()
    time.sleep(0.02)
    move_task.resume()
    time.sleep(0.02)
    move_task.cancel()
    assert move_task.wait(timeout = 2) is True
    wander_mouse = Mouse(MousePhysics(duration = 0.03, wander_delay = 0.05))
    monkeypatch.setattr(wander_module, "Screen", lambda: SimpleNamespace(work_area = (0, 0, 1_000, 1_000)))
    wander_task = scheduler.once(lambda: wander_mouse.wander(duration = 1))
    time.sleep(0.04)
    wander_task.pause()
    time.sleep(0.02)
    wander_task.resume()
    wander_task.cancel()
    assert wander_task.wait(timeout = 2) is True
    keyboard = Keyboard()
    hotkey_task = scheduler.once(lambda: keyboard.hotkey("ctrl", "a"))
    hotkey_task.cancel()
    assert hotkey_task.wait(timeout = 2) is True
    released = []
    key_pressed = threading.Event()
    key_released_on_pause = threading.Event()

    def record_send_key(key, key_released = False):
        released.append((key, key_released))
        if key_released: key_released_on_pause.set()
        else: key_pressed.set()

    monkeypatch.setattr(write_module, "_is_caps_lock_active", lambda: False)
    monkeypatch.setattr(write_module, "_get_character_action", lambda ch, _layout = None: (ord(ch), 0))
    monkeypatch.setattr(write_module, "_get_active_keyboard_layout", lambda: 0)
    monkeypatch.setattr(write_module, "_get_keyboard_layout_map", lambda _layout: None)
    monkeypatch.setattr(write_module, "_send_key", record_send_key)
    overlap_physics = KeyboardPhysics(
        press_delay = 0.01,
        press_delay_variation = 0,
        press_duration = 0.2,
        press_duration_variation = 0,
        typing_key_overlap_chance = 1,
        typing_key_overlap_duration = 0.02,
        typing_key_overlap_duration_variation = 0,
        typing_error_chance = 0
    )
    overlap_keyboard = Keyboard(overlap_physics)
    overlap_task = scheduler.once(lambda: overlap_keyboard.write("abcdefgh"))
    assert key_pressed.wait(timeout = 2)
    overlap_task.pause()
    assert key_released_on_pause.wait(timeout = 2)
    overlap_task.resume()
    time.sleep(0.02)
    overlap_task.cancel()
    assert overlap_task.wait(timeout = 2) is True
    assert _ACTIVE_TASK.get() is None

def test_every_after_completion_mode_waits_full_interval_between_runs():
    scheduler = Scheduler()
    timestamps = []
    done_three = threading.Event()

    def job():
        start = time.perf_counter()
        time.sleep(0.05)
        end = time.perf_counter()
        timestamps.append((start, end))
        if len(timestamps) >= 3: done_three.set()
        return len(timestamps)

    task = scheduler.every(0.08, job, interval_mode = "After_Completion")
    try:
        assert done_three.wait(timeout = 3)
        assert not task.is_done
    finally:
        task.cancel()
        assert task.wait(timeout = 2) is True
    assert task.result >= 3
    for index in range(1, 3):
        gap_after_end = timestamps[index][0] - timestamps[index - 1][1]
        assert gap_after_end >= 0.065

def test_every_respects_initial_delay_validation_and_stops_on_exception():
    scheduler = Scheduler()
    with pytest.raises(TypeError, match = "callable"): scheduler.every(1, cast(Any, None))
    with pytest.raises(ValueError, match = "Interval must be greater than 0"):
        scheduler.every(0, lambda: None)
    with pytest.raises(ValueError, match = "Interval cannot be negative"):
        scheduler.every(-1, lambda: None)
    with pytest.raises(ValueError, match = "Delay cannot be negative"):
        scheduler.every(1, lambda: None, delay = -1)
    with pytest.raises(ValueError, match = "interval mode"):
        scheduler.every(1, lambda: None, interval_mode = cast(Any, "invalid"))
    with pytest.raises(ValueError, match = "interval mode"):
        scheduler.every(1, lambda: None, interval_mode = cast(Any, 123))
    first_run_at = []
    start_time = time.perf_counter()
    delayed = scheduler.every(0.5, lambda: first_run_at.append(time.perf_counter()), delay = 0.08)
    try:
        while not first_run_at and time.perf_counter() - start_time < 2: time.sleep(0.01)
        assert first_run_at and first_run_at[0] - start_time >= 0.06
    finally:
        delayed.cancel()
        assert delayed.wait(timeout = 2) is True
    calls = 0

    def fail_on_second():
        nonlocal calls
        calls += 1
        if calls == 2: raise ValueError("boom")

    failing_task = scheduler.every(0.01, fail_on_second)
    with pytest.raises(ValueError, match = "boom"): failing_task.wait(timeout = 2)
    assert failing_task.is_done
    assert calls == 2
    missing_fn_task = Task()
    _Every(
        0.01, lambda: None, tasks = scheduler._tasks, tasks_lock = scheduler._lock
    )._run(missing_fn_task)
    with pytest.raises(RuntimeError, match = "must have a function"): missing_fn_task.wait(timeout = 2)

def test_every_propagates_keyboard_interrupt_through_task_wait():
    def interrupt(): raise KeyboardInterrupt

    task = Scheduler().every(0.01, interrupt)
    with pytest.raises(KeyboardInterrupt): task.wait(timeout = 2)
    assert task.is_done

@pytest.mark.parametrize("times", (1, 2))
def test_every_completes_after_requested_number_of_executions_without_final_interval(times):
    scheduler = Scheduler()
    executions = []
    final_execution = threading.Event()

    def callback():
        executions.append(len(executions) + 1)
        if len(executions) == times: final_execution.set()
        return len(executions)

    task = scheduler.every(0.25, callback, times = times)
    assert final_execution.wait(timeout = 2)
    assert task.wait(timeout = 0.1) is True
    assert task.is_done
    assert executions == list(range(1, times + 1))
    assert task.result == times

def test_every_validates_execution_limit():
    scheduler = Scheduler()
    for times in (0, -1):
        with pytest.raises(ValueError, match = "Times must be greater than 0"):
            scheduler.every(1, lambda: None, times = times)
    for times in (True, 1.5, "2"):
        with pytest.raises(TypeError, match = "Times must be an integer or None"):
            scheduler.every(1, lambda: None, times = cast(Any, times))

def test_every_from_start_mode_subtracts_execution_duration_and_skips_overrun_waits():
    scheduler = Scheduler()
    starts = []
    done_three = threading.Event()

    def short_job():
        starts.append(time.perf_counter())
        time.sleep(0.05)
        if len(starts) >= 3: done_three.set()

    task = scheduler.every(0.12, short_job, interval_mode = "FROM_START")
    try: assert done_three.wait(timeout = 3)
    finally:
        task.cancel()
        assert task.wait(timeout = 2) is True
    assert starts[1] - starts[0] < 0.165
    assert starts[2] - starts[1] < 0.165
    overrun_starts = []
    done_overrun = threading.Event()

    def slow_job():
        overrun_starts.append(time.perf_counter())
        time.sleep(0.09)
        if len(overrun_starts) >= 3: done_overrun.set()

    overrun_task = scheduler.every(0.04, slow_job, interval_mode = "from_start")
    try: assert done_overrun.wait(timeout = 3)
    finally:
        overrun_task.cancel()
        assert overrun_task.wait(timeout = 2) is True
    assert overrun_starts[1] - overrun_starts[0] < 0.13

def test_every_from_start_excludes_paused_time_inside_callback():
    scheduler = Scheduler()
    run_times = []
    in_first_run = threading.Event()
    second_run = threading.Event()

    def work():
        run_times.append(time.perf_counter())
        if len(run_times) == 1:
            in_first_run.set()
            Timing().wait(0.08)
        elif len(run_times) >= 2: second_run.set()

    task = scheduler.every(0.12, work, interval_mode = "from_start")
    try:
        assert in_first_run.wait(timeout = 2)
        time.sleep(0.03)
        task.pause()
        time.sleep(0.15)
        task.resume()
        assert second_run.wait(timeout = 2)
    finally:
        task.cancel()
        assert task.wait(timeout = 2) is True
    assert run_times[1] - run_times[0] >= 0.22

def test_scheduler_bulk_pause_resume_cancel_and_context_manager():
    scheduler_1 = Scheduler()
    scheduler_2 = Scheduler()
    scheduler_1_callback_markers = []
    scheduler_2_callback_runs = []
    scheduler_2_three_runs_event = threading.Event()

    def record_scheduler_2_callback_execution():
        scheduler_2_callback_runs.append(1)
        if len(scheduler_2_callback_runs) >= 3: scheduler_2_three_runs_event.set()

    scheduler_1_repeating_task = scheduler_1.every(0.02, lambda: scheduler_1_callback_markers.append(1))
    scheduler_1_delayed_task = scheduler_1.once(lambda: scheduler_1_callback_markers.append(2), delay = 5)
    scheduler_2_repeating_task = scheduler_2.every(0.02, record_scheduler_2_callback_execution)
    try:
        scheduler_1.pause()
        assert scheduler_1_repeating_task.is_paused and scheduler_1_delayed_task.is_paused
        assert not scheduler_2_repeating_task.is_paused
        assert scheduler_2_three_runs_event.wait(timeout = 2)
        scheduler_1_callback_count_while_paused = len(scheduler_1_callback_markers)
        time.sleep(0.06)
        assert len(scheduler_1_callback_markers) == scheduler_1_callback_count_while_paused
        scheduler_1.resume()
        assert not scheduler_1_repeating_task.is_paused and not scheduler_1_delayed_task.is_paused
        scheduler_1.cancel(wait = True)
        assert scheduler_1_repeating_task.is_done and scheduler_1_delayed_task.is_done
        assert not scheduler_2_repeating_task.is_done
        reused_scheduler_1_task = scheduler_1.once(lambda: "reused")
        assert reused_scheduler_1_task.wait(timeout = 2) is True
        assert reused_scheduler_1_task.result == "reused"
    finally:
        scheduler_1.cancel(wait = True)
        scheduler_2.cancel(wait = True)
    with pytest.raises(ValueError, match = "(?i)timeout"): scheduler_1.cancel(wait = True, timeout = -1)
    with Scheduler() as scoped_scheduler:
        scoped_task = scoped_scheduler.every(0.02, lambda: None)
        assert not scoped_task.is_done
    assert scoped_task.is_done
    self_cancel_done = threading.Event()
    self_scheduler = Scheduler()

    def cancel_self():
        self_scheduler.cancel(wait = True, timeout = 1)
        self_cancel_done.set()

    self_task = self_scheduler.once(cancel_self)
    assert self_cancel_done.wait(timeout = 2)
    assert self_task.wait(timeout = 2) is True

def test_scheduler_wait_returns_true_when_no_tasks_remain_and_validates_timeout():
    scheduler = Scheduler()
    assert scheduler.wait() is True
    with pytest.raises(ValueError, match = "(?i)timeout"): scheduler.wait(timeout = -1)

def test_scheduler_wait_waits_for_active_tasks_and_respects_timeout():
    scheduler = Scheduler()
    release = threading.Event()
    started_events = [threading.Event(), threading.Event()]

    def wait_for_release(started_event):
        started_event.set()
        release.wait()

    for started_event in started_events:
        scheduler.once(lambda started_event = started_event: wait_for_release(started_event))
    try:
        assert all(started_event.wait(timeout = 2) for started_event in started_events)
        assert scheduler.wait(timeout = 0.01) is False
    finally: release.set()
    assert scheduler.wait(timeout = 2) is True

def test_scheduler_wait_without_timeout_waits_until_tasks_finish(monkeypatch):
    scheduler = Scheduler()
    task_started = threading.Event()
    release_task = threading.Event()
    task = scheduler.once(lambda: (task_started.set(), release_task.wait()))
    assert task_started.wait(timeout = 2)
    wait_started = threading.Event()
    original_event_wait = task._done_event.wait

    def track_event_wait(timeout = None):
        wait_started.set()
        return original_event_wait(timeout = timeout)

    monkeypatch.setattr(task._done_event, "wait", track_event_wait)
    wait_finished = threading.Event()
    wait_results = []

    def wait_for_scheduler():
        wait_results.append(scheduler.wait())
        wait_finished.set()

    wait_thread = threading.Thread(target = wait_for_scheduler)
    wait_thread.start()
    try:
        assert wait_started.wait(timeout = 2)
        assert not wait_finished.is_set()
        release_task.set()
        assert wait_finished.wait(timeout = 2)
    finally:
        release_task.set()
        wait_thread.join(timeout = 2)
    assert not wait_thread.is_alive()
    assert wait_results == [True]

def test_scheduler_wait_uses_call_snapshot_and_raises_after_all_tasks_finish(monkeypatch):
    scheduler = Scheduler()
    release_initial_tasks = threading.Event()
    initial_tasks_started = [threading.Event(), threading.Event()]
    second_initial_task_finished = threading.Event()

    def raise_after_release():
        initial_tasks_started[0].set()
        assert release_initial_tasks.wait(timeout = 2)
        raise ValueError("scheduled task failure")

    def finish_after_release():
        initial_tasks_started[1].set()
        assert release_initial_tasks.wait(timeout = 2)
        second_initial_task_finished.set()

    failing_task = scheduler.once(raise_after_release)
    completing_task = scheduler.once(finish_after_release)
    assert all(started_event.wait(timeout = 2) for started_event in initial_tasks_started)
    task_wait_started = threading.Event()

    def track_event_wait(original_event_wait):
        def wait(timeout = None):
            task_wait_started.set()
            return original_event_wait(timeout = timeout)

        return wait

    for task in (failing_task, completing_task):
        monkeypatch.setattr(task._done_event, "wait", track_event_wait(task._done_event.wait))

    scheduler_wait_finished = threading.Event()
    raised_errors = []

    def wait_for_scheduler():
        try:
            scheduler.wait(timeout = 2)
        except BaseException as error:
            raised_errors.append(error)
        finally:
            scheduler_wait_finished.set()

    scheduler_wait_thread = threading.Thread(target = wait_for_scheduler)
    scheduler_wait_thread.start()
    later_task_release = threading.Event()
    later_task_started = threading.Event()
    later_task = None
    try:
        assert task_wait_started.wait(timeout = 2)

        def wait_for_later_release():
            later_task_started.set()
            later_task_release.wait()

        later_task = scheduler.once(wait_for_later_release)
        assert later_task_started.wait(timeout = 2)
        release_initial_tasks.set()
        assert scheduler_wait_finished.wait(timeout = 2)
        assert len(raised_errors) == 1
        assert isinstance(raised_errors[0], ValueError)
        assert second_initial_task_finished.is_set()
        assert not later_task.is_done
    finally:
        release_initial_tasks.set()
        later_task_release.set()
        scheduler.cancel(wait = True, timeout = 2)
        scheduler_wait_thread.join(timeout = 2)
    assert not scheduler_wait_thread.is_alive()
    assert later_task is not None and later_task.wait(timeout = 2) is True

def test_scheduler_wait_excludes_the_calling_task():
    scheduler = Scheduler()
    returned_from_wait = threading.Event()

    def wait_from_scheduler_task():
        assert scheduler.wait(timeout = 1) is True
        returned_from_wait.set()

    task = scheduler.once(wait_from_scheduler_task)
    assert returned_from_wait.wait(timeout = 2)
    assert task.wait(timeout = 2) is True

def test_task_pause_and_resume_preserve_remaining_delay_and_timing_wait():
    scheduler = Scheduler()
    executed = threading.Event()
    start_time = time.perf_counter()
    delayed_task = scheduler.once(lambda: executed.set(), delay = 0.15)
    time.sleep(0.04)
    delayed_task.pause()
    delayed_task.pause()
    assert delayed_task.is_paused
    assert not executed.wait(timeout = 0.16)
    delayed_task.resume()
    delayed_task.resume()
    assert not delayed_task.is_paused
    assert executed.wait(timeout = 2)
    assert time.perf_counter() - start_time >= 0.25
    assert delayed_task.wait(timeout = 2) is True
    delayed_task.pause()
    delayed_task.resume()
    assert not delayed_task.is_paused
    wait_started = threading.Event()
    wait_finished = threading.Event()

    def timed_wait():
        wait_started.set()
        Timing().wait(0.15)
        wait_finished.set()

    wait_task = scheduler.once(timed_wait)
    assert wait_started.wait(timeout = 2)
    time.sleep(0.04)
    wait_task.pause()
    assert not wait_finished.wait(timeout = 0.16)
    wait_task.resume()
    assert wait_finished.wait(timeout = 2)
    assert wait_task.wait(timeout = 2) is True

def test_task_and_scheduler_edge_branches():
    scheduler = Scheduler()
    non_blocking_task = scheduler.every(0.5, lambda: None, delay = 5)
    scheduler.cancel(wait = False)
    assert non_blocking_task.wait(timeout = 2) is True
    delayed_every = scheduler.every(0.5, lambda: None, delay = 5)
    delayed_every.cancel()
    assert delayed_every.wait(timeout = 2) is True
    pre_cancelled_once = Task()
    pre_cancelled_once.cancel()
    pre_cancelled_once.cancel()
    pre_cancelled_once.pause()
    pre_cancelled_once.resume()
    _Once(lambda: None, tasks = scheduler._tasks, tasks_lock = scheduler._lock)._run(pre_cancelled_once)
    assert pre_cancelled_once.is_done
    pre_cancelled_every = Task()
    pre_cancelled_every.cancel()
    _Every(
        0.1, lambda: None, tasks = scheduler._tasks, tasks_lock = scheduler._lock
    )._run(pre_cancelled_every)
    assert pre_cancelled_every.is_done
    paused_task = Task()
    paused_task.pause()
    paused_task._reset_paused_duration()
    assert paused_task._wait_with_pause(0.001, return_on_pause = True) is False
    time.sleep(0.01)
    assert paused_task._total_paused_seconds() > 0
    assert paused_task._consume_paused_duration() > 0
    resume_timer = threading.Timer(0.02, paused_task.resume)
    resume_timer.start()
    try: assert paused_task._checkpoint() is True
    finally: resume_timer.join(timeout = 2)
    paused_task._pause_started_at = None
    paused_task._accumulate_active_pause_locked()
    paused_task.cancel()
    assert paused_task._wait_with_pause(0) is False
    ready_task = Task()
    assert ready_task._wait_with_pause(0) is True
    spin_task = Task()
    stop_event = threading.Event()
    timer = threading.Timer(0.02, stop_event.set)
    timer.start()
    try: assert spin_task._wait_with_pause(5, stop_event = stop_event) is False
    finally: timer.join(timeout = 2)
    immediate_stop_task = Task()
    assert immediate_stop_task._wait_with_pause(
        0.001, stop_event = cast(Any, SimpleNamespace(is_set = lambda: True))
    ) is False
    pause_during_spin_task = Task()
    pause_during_spin_task.pause()
    assert pause_during_spin_task._wait_with_pause(0.001, return_on_pause = True) is False
    pause_during_spin_task.resume()

def test_abstract_scheduler_action_probe():
    class SchedulerActionProbe(_SchedulerAction):
        def execute(self): return super().execute()

    assert SchedulerActionProbe().execute() is None

def test_controller_executes_actions_queries_and_exposes_only_result():
    controller = _Controller1()
    assert not hasattr(controller, "results")
    assert not hasattr(controller, "last_result")
    assert not hasattr(controller, "asynchronous")
    assert not hasattr(controller, "wait")
    assert not hasattr(controller, "wait_random")
    assert not hasattr(controller, "wait_until")

    class Action:
        def execute(self): return 123

    class Query:
        def execute(self): return "query-value"

    assert controller._execute_action(Action()) is controller
    assert controller.result == 123
    assert controller._execute_query(Query()) == "query-value"

def test_controllers_run_concurrently_without_holding_lock_during_wait():
    scheduler = Scheduler()
    mouse = Mouse()
    keyboard = Keyboard()
    events = []
    in_wait = threading.Event()
    release_wait = threading.Event()

    def mouse_and_wait_sequence():
        mouse._execute_action(SimpleNamespace(execute = lambda: events.append("mouse-1")))
        in_wait.set()
        assert release_wait.wait(timeout = 2)
        mouse._execute_action(SimpleNamespace(execute = lambda: events.append("mouse-2")))

    def keyboard_sequence():
        keyboard._execute_action(SimpleNamespace(execute = lambda: events.append("keyboard")))

    mouse_task = scheduler.once(mouse_and_wait_sequence)
    assert in_wait.wait(timeout = 2)
    keyboard_task = scheduler.once(keyboard_sequence)
    assert keyboard_task.wait(timeout = 2) is True
    mouse._execute_action(SimpleNamespace(execute = lambda: events.append("mouse-main")))
    release_wait.set()
    assert mouse_task.wait(timeout = 2) is True
    assert "keyboard" in events and "mouse-main" in events and "mouse-2" in events

def test_controller_skips_action_when_kill_switch_or_cancelled():
    controller = _Controller1()
    ran = []

    class Action:
        def execute(self): ran.append(True)

    KILL_SWITCH_EVENT.set()
    try:
        assert controller._execute_action(Action()) is controller
        assert ran == []
    finally: KILL_SWITCH_EVENT.clear()

def test_controller_skips_action_when_kill_switch_sets_while_waiting_for_lock():
    controller = _Controller1()
    worker_waiting = threading.Event()
    ran = []

    class Action:
        def execute(self): ran.append(True)

    with lock(controller):
        thread = threading.Thread(
            target = lambda: (worker_waiting.set(), controller._execute_action(Action()))
        )
        thread.start()
        assert worker_waiting.wait(timeout = 2)
        time.sleep(0.02)
        KILL_SWITCH_EVENT.set()
    try:
        thread.join(timeout = 2)
        assert not thread.is_alive()
        assert ran == []
    finally: KILL_SWITCH_EVENT.clear()

def test_lock_on_instance_allows_other_instances_but_serializes_same_instance():
    controller_1 = _Controller1()
    controller_2 = _Controller1()
    entered_lock = threading.Event()
    release_lock = threading.Event()
    second_instance_ran = threading.Event()
    same_instance_ran = threading.Event()

    class MarkAction:
        def __init__(self, event): self.event = event

        def execute(self): self.event.set()

    def hold_instance_lock():
        with lock(controller_1):
            entered_lock.set()
            assert release_lock.wait(timeout = 2)
            controller_1._execute_action(MarkAction(threading.Event()))

    holder = threading.Thread(target = hold_instance_lock)
    holder.start()
    assert entered_lock.wait(timeout = 2)
    other_thread = threading.Thread(
        target = lambda: controller_2._execute_action(MarkAction(second_instance_ran))
    )
    same_thread = threading.Thread(
        target = lambda: controller_1._execute_action(MarkAction(same_instance_ran))
    )
    other_thread.start()
    same_thread.start()
    assert second_instance_ran.wait(timeout = 2)
    assert not same_instance_ran.wait(timeout = 0.05)
    release_lock.set()
    holder.join(timeout = 2)
    other_thread.join(timeout = 2)
    same_thread.join(timeout = 2)
    assert same_instance_ran.is_set()

def test_lock_on_class_waits_for_active_instance_lock_and_blocks_all_instances():
    controller_1 = _Controller1()
    controller_2 = _Controller1()
    other_controller = _Controller2()
    instance_locked = threading.Event()
    release_instance = threading.Event()
    class_lock_waiting = threading.Event()
    class_lock_acquired = threading.Event()
    release_class = threading.Event()
    other_instance_ran = threading.Event()
    unrelated_controller_ran = threading.Event()

    class MarkAction:
        def __init__(self, event): self.event = event

        def execute(self): self.event.set()

    def hold_instance_then_release():
        with lock(controller_1):
            instance_locked.set()
            assert release_instance.wait(timeout = 2)

    def hold_class_lock():
        with lock(_Controller1):
            class_lock_acquired.set()
            with lock(_Controller1):
                with lock(controller_1):
                    controller_1._execute_action(MarkAction(threading.Event()))
                    assert release_class.wait(timeout = 2)

    instance_holder = threading.Thread(target = hold_instance_then_release)
    instance_holder.start()
    assert instance_locked.wait(timeout = 2)
    holder = threading.Thread(target = lambda: (class_lock_waiting.set(), hold_class_lock()))
    holder.start()
    assert class_lock_waiting.wait(timeout = 2)
    assert not class_lock_acquired.wait(timeout = 0.05)
    release_instance.set()
    instance_holder.join(timeout = 2)
    assert class_lock_acquired.wait(timeout = 2)
    blocked_thread = threading.Thread(
        target = lambda: controller_2._execute_action(MarkAction(other_instance_ran))
    )
    parallel_thread = threading.Thread(
        target = lambda: other_controller._execute_action(MarkAction(unrelated_controller_ran))
    )
    blocked_thread.start()
    parallel_thread.start()
    assert unrelated_controller_ran.wait(timeout = 2)
    assert not other_instance_ran.wait(timeout = 0.05)
    release_class.set()
    holder.join(timeout = 2)
    blocked_thread.join(timeout = 2)
    parallel_thread.join(timeout = 2)
    assert other_instance_ran.is_set()

def test_cancelled_task_waiting_for_controller_lock_skips_action():
    controller = _Controller1()
    scheduler = Scheduler()
    waiting_for_lock = threading.Event()
    action_ran = []

    class TrackingAction:
        def execute(self): action_ran.append(True)

    with lock(controller):
        task = scheduler.once(
            lambda: (waiting_for_lock.set(), controller._execute_action(TrackingAction()))
        )
        assert waiting_for_lock.wait(timeout = 2)
        time.sleep(0.02)
        task.cancel()
    assert task.wait(timeout = 2) is True
    assert action_ran == []

def test_lock_multi_target_avoids_deadlocks_and_validates_arguments():
    controller_1 = _Controller1()
    controller_2 = _Controller2()
    errors = []

    def worker(first, second):
        try:
            for _ in range(10):
                with lock(first, second, first):
                    first._execute_action(type("Noop", (), {"execute": staticmethod(lambda: None)})())
                    second._execute_action(type("Noop", (), {"execute": staticmethod(lambda: None)})())
        except BaseException as error: errors.append(error)

    thread_1 = threading.Thread(target = worker, args = (controller_1, controller_2))
    thread_2 = threading.Thread(target = worker, args = (controller_2, controller_1))
    thread_1.start()
    thread_2.start()
    thread_1.join(timeout = 5)
    thread_2.join(timeout = 5)
    assert not thread_1.is_alive() and not thread_2.is_alive()
    assert errors == []
    with lock(_Controller1, controller_1): pass
    with lock(controller_1):
        with pytest.raises(RuntimeError, match = "class-wide lock"):
            with lock(_Controller1): pass
    with pytest.raises(ValueError, match = "At least one"):
        with lock(): pass
    with pytest.raises(TypeError, match = "controller"):
        with lock(Controller): pass
    with pytest.raises(TypeError, match = "controller"):
        with lock("invalid"): pass

def test_real_kill_switch_interrupts_a_genuinely_busy_scheduler_thread(monkeypatch):
    scheduler = Scheduler()
    iterations = []

    def busy_function():
        count = 0
        end_time = time.perf_counter() + 5
        while time.perf_counter() < end_time: count += 1
        iterations.append(count)

    task = scheduler.once(busy_function)
    main_thread_id = threading.get_ident()
    real_asynchronous_raise = kill_switch_module._asynchronous_raise

    def raise_on_scheduler_threads(thread_id, exception_type):
        if thread_id != main_thread_id: real_asynchronous_raise(thread_id, exception_type)

    monkeypatch.setattr(kill_switch_module, "_asynchronous_raise", raise_on_scheduler_threads)
    timer = threading.Timer(0.2, trigger_kill_switch)
    timer.start()
    start_time = time.perf_counter()
    try:
        with pytest.raises(KillSwitchTriggered): task.wait()
        elapsed = time.perf_counter() - start_time
    finally: timer.join(timeout = 2)
    assert elapsed < 1

def test_trigger_kill_switch_unblocks_paused_task():
    scheduler = Scheduler()
    task = scheduler.once(lambda: None, delay = 5)
    task.pause()
    assert task.is_paused
    start_time = time.perf_counter()
    trigger_kill_switch()
    try: assert task.wait(timeout = 2) is True
    except KillSwitchTriggered: pass
    assert time.perf_counter() - start_time < 1
    assert task.is_done
    assert not task.is_paused

def test_trigger_kill_switch_reaches_more_than_one_live_scheduler_thread(monkeypatch):
    def busy_function():
        end_time = time.perf_counter() + 2
        while time.perf_counter() < end_time: pass

    scheduler_1, scheduler_2 = Scheduler(), Scheduler()
    task_1 = scheduler_1.once(busy_function)
    task_2 = scheduler_2.once(busy_function)
    main_thread_id = threading.get_ident()
    real_asynchronous_raise = kill_switch_module._asynchronous_raise

    def raise_on_scheduler_threads(thread_id, exception_type):
        if thread_id != main_thread_id: real_asynchronous_raise(thread_id, exception_type)

    monkeypatch.setattr(kill_switch_module, "_asynchronous_raise", raise_on_scheduler_threads)
    timer = threading.Timer(0.1, trigger_kill_switch)
    timer.start()
    interrupted = 0
    try:
        for task in (task_1, task_2):
            try: task.wait(timeout = 2)
            except KillSwitchTriggered: interrupted += 1
    finally: timer.join(timeout = 2)
    assert interrupted == 2

def test_trigger_kill_switch_is_idempotent_and_does_not_rescan_threads_when_set():
    KILL_SWITCH_EVENT.set()
    real_enumerate = threading.enumerate
    calls = {"count": 0}

    def spy_enumerate():
        calls["count"] += 1
        return real_enumerate()

    kill_switch_module.threading.enumerate = spy_enumerate
    try:
        trigger_kill_switch()
        assert calls["count"] == 0
    finally:
        kill_switch_module.threading.enumerate = real_enumerate
        KILL_SWITCH_EVENT.clear()

def test_trigger_kill_switch_ignores_completed_scheduler_tasks(monkeypatch):
    class CompletedThread:
        ident = 200
        name = "scheduler_thread_completed"

        @staticmethod
        def is_alive(): return True

    class CompletedTask:
        _thread = CompletedThread()
        is_done = True

        @staticmethod
        def cancel(): pass

    fake_kill_switch_event = threading.Event()
    recorded_calls = []
    monkeypatch.setattr(kill_switch_module, "KILL_SWITCH_EVENT", fake_kill_switch_event)
    monkeypatch.setattr(task_module, "_ACTIVE_TASKS", {CompletedTask()})
    monkeypatch.setattr(kill_switch_module.threading, "get_ident", lambda: 100)
    monkeypatch.setattr(kill_switch_module.threading, "enumerate", lambda: [CompletedThread()])
    monkeypatch.setattr(kill_switch_module.threading, "main_thread", lambda: object())
    monkeypatch.setattr(kill_switch_module, "_is_thread_in_interruptible_wait", lambda _: False)
    monkeypatch.setattr(
        kill_switch_module, "_asynchronous_raise", lambda *arguments: recorded_calls.append(arguments)
    )
    kill_switch_module.trigger_kill_switch()
    assert fake_kill_switch_event.is_set()
    assert recorded_calls == []

def test_trigger_kill_switch_ignores_unrelated_alive_threads(monkeypatch):
    class UnrelatedAliveThread:
        ident = 200
        name = "unrelated-background-thread"

        @staticmethod
        def is_alive(): return True

    fake_kill_switch_event = threading.Event()
    recorded_calls = []
    monkeypatch.setattr(kill_switch_module, "KILL_SWITCH_EVENT", fake_kill_switch_event)
    monkeypatch.setattr(kill_switch_module.threading, "get_ident", lambda: 100)
    monkeypatch.setattr(kill_switch_module.threading, "enumerate", lambda: [UnrelatedAliveThread()])
    monkeypatch.setattr(kill_switch_module.threading, "main_thread", lambda: object())
    monkeypatch.setattr(
        kill_switch_module, "_asynchronous_raise", lambda *arguments: recorded_calls.append(arguments)
    )
    kill_switch_module.trigger_kill_switch()
    assert fake_kill_switch_event.is_set()
    assert recorded_calls == []

def test_asynchronous_raise_with_no_thread_id_does_nothing():
    _asynchronous_raise(None, KillSwitchTriggered)

def test_asynchronous_raise_with_a_nonexistent_thread_id_does_nothing():
    _asynchronous_raise(999_999_999, KillSwitchTriggered)