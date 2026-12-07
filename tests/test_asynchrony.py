from advanced_automation_utilities import KillSwitchTriggered
from advanced_automation_utilities._queueable_controller import _QueueableController
from advanced_automation_utilities._task import Task
from advanced_automation_utilities._kill_switch_event import trigger_kill_switch, KILL_SWITCH_EVENT
from advanced_automation_utilities._kill_switch_event import _asynchronous_raise
import advanced_automation_utilities._kill_switch_event as kill_switch_module
from hypothesis.stateful import RuleBasedStateMachine, rule, invariant
from hypothesis import settings
from typing import Any, cast
import threading
import pytest
import time

class AsyncStateMachine(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.controller = _QueueableController()
        self.tasks = []

    @rule()
    def submit_a_function(self):
        task = self.controller.asynchronous(lambda: self.controller.wait(0.01))
        self.tasks.append(task)

    @rule()
    def cancel_a_task(self):
        if self.tasks: self.tasks[-1].cancel()

    @rule()
    def trigger_kill_switch(self):
        trigger_kill_switch()
        KILL_SWITCH_EVENT.clear()

    @invariant()
    def test_no_task_silently_hangs_forever(self):
        for task in self.tasks: assert task._done_event.wait(timeout = 2)

    def teardown(self):
        trigger_kill_switch()
        try:
            for task in self.tasks:
                if not task._done_event.wait(timeout = 1): continue
                try: task.wait()
                except KillSwitchTriggered: pass
        finally: KILL_SWITCH_EVENT.clear()

TestAsyncStateMachine = AsyncStateMachine.TestCase
TestAsyncStateMachine.settings = settings(deadline = None, stateful_step_count = 15)

def test_controller_context_manager_closes_without_a_worker():
    controller = _QueueableController()
    with controller as entered_controller: assert entered_controller is controller
    assert controller._worker_thread is None

def test_controller_context_manager_joins_the_worker_after_sending_a_sentinel():
    controller = _QueueableController()
    function_started = threading.Event()
    release_function = threading.Event()
    task = None

    def function():
        function_started.set()
        release_function.wait()

    release_timer = None
    with controller as entered_controller:
        assert entered_controller is controller
        task = controller.asynchronous(function)
        try:
            assert function_started.wait(timeout = 2)
            release_timer = threading.Timer(0.05, release_function.set)
            release_timer.start()
        finally:
            if release_timer is None: release_function.set()
    if release_timer is not None: release_timer.join(timeout = 2)
    assert task is not None and task.is_done
    assert controller._worker_thread is None

def test_asynchronous_returns_before_its_function_finishes():
    controller = _QueueableController()
    release_function = threading.Event()
    function_started = threading.Event()

    def function():
        function_started.set()
        release_function.wait()

    task = controller.asynchronous(function)
    try:
        assert function_started.wait(timeout = 2)
        assert not task.is_done
    finally: release_function.set()
    assert task.wait(timeout = 2) is True

def test_functions_on_the_same_controller_run_sequentially_in_fifo_order():
    controller = _QueueableController()
    first_started = threading.Event()
    release_first = threading.Event()
    execution_order = []

    def first_function():
        execution_order.append("first-start")
        first_started.set()
        release_first.wait()
        execution_order.append("first-end")

    first_task = controller.asynchronous(first_function)
    assert first_started.wait(timeout = 2)
    second_task = controller.asynchronous(lambda: execution_order.append("second"))
    release_first.set()
    assert first_task.wait(timeout = 2) is True
    assert second_task.wait(timeout = 2) is True
    assert execution_order == ["first-start", "first-end", "second"]

def test_async_function_runs_controller_actions_on_the_worker_thread():
    controller = _QueueableController()
    execution_threads = []

    class RecordAction:
        def execute(self): execution_threads.append(threading.current_thread())

    task = controller.asynchronous(lambda: controller._execute_or_queue(RecordAction()))
    assert task.wait(timeout = 2) is True
    assert len(execution_threads) == 1
    assert execution_threads[0].name.startswith("worker_thread_")
    assert len(task.results) == 1

def test_async_function_return_value_is_stored_on_the_task():
    controller = _QueueableController()
    task = controller.asynchronous(lambda: 42)
    assert task.wait(timeout = 2) is True
    assert task.result == 42

def test_async_functions_can_be_cancelled_before_the_worker_starts_them():
    controller = _QueueableController()
    first_started = threading.Event()
    release_first = threading.Event()
    second_ran = []

    def first_function():
        first_started.set()
        release_first.wait()

    first_task = controller.asynchronous(first_function)
    assert first_started.wait(timeout = 2)
    second_task = controller.asynchronous(lambda: second_ran.append(True))
    second_task.cancel()
    release_first.set()
    assert first_task.wait(timeout = 2) is True
    assert second_task.wait(timeout = 2) is True
    assert second_ran == []

def test_cancellation_event_is_forwarded_to_actions_and_skips_later_actions():
    controller = _QueueableController()
    action_started = threading.Event()
    action_stopped = threading.Event()
    later_action_ran = []

    class WaitForCancellation:
        def execute(self, stop_event = None):
            assert stop_event is not None
            action_started.set()
            assert stop_event.wait(timeout = 2)
            action_stopped.set()

    def function():
        controller._execute_or_queue(WaitForCancellation())
        controller._execute_or_queue(
            type("LaterAction", (), {"execute": staticmethod(lambda: later_action_ran.append(True))})()
        )

    task = controller.asynchronous(function)
    assert action_started.wait(timeout = 2)
    task.cancel()
    assert task.wait(timeout = 2) is True
    assert action_stopped.is_set()
    assert later_action_ran == []

def test_exception_in_async_function_is_raised_by_task_wait():
    controller = _QueueableController()
    task = controller.asynchronous(lambda: (_ for _ in ()).throw(ValueError("failure")))
    with pytest.raises(ValueError, match = "failure"): task.wait(timeout = 2)
    assert task.is_done

def test_an_async_function_rejects_non_callable_values():
    controller = _QueueableController()
    with pytest.raises(TypeError, match = "callable"): controller.asynchronous(cast(Any, None))

def test_controller_wait_methods_execute_and_return_the_controller():
    controller = _QueueableController()
    assert controller.wait(0) is controller
    assert controller.wait_random(0, 0) is controller
    assert controller.wait_until(lambda: True) is controller

def test_synchronous_controller_actions_do_not_overlap_an_async_function():
    controller = _QueueableController()
    function_started = threading.Event()
    release_function = threading.Event()
    action_finished = threading.Event()

    def async_function():
        function_started.set()
        release_function.wait()

    class RecordAction:
        def execute(self): action_finished.set()

    task = controller.asynchronous(async_function)
    assert function_started.wait(timeout = 2)
    action_thread = threading.Thread(target = lambda: controller._execute_or_queue(RecordAction()))
    action_thread.start()
    assert not action_finished.wait(timeout = 0.05)
    release_function.set()
    action_thread.join(timeout = 2)
    assert action_finished.is_set()
    assert task.wait(timeout = 2) is True

def test_task_wait_with_timeout_returns_false_then_true():
    controller = _QueueableController()
    release_function = threading.Event()
    task = controller.asynchronous(lambda: release_function.wait())
    assert task.wait(timeout = 0.01) is False
    release_function.set()
    assert task.wait(timeout = 2) is True

def test_task_wait_with_negative_timeout_raises_value_error():
    with pytest.raises(ValueError, match = "(?i)timeout"): Task().wait(timeout = -1)

def test_cancelled_task_waiting_for_the_execution_lock_is_not_run(monkeypatch):
    controller = _QueueableController()
    worker_waiting_for_lock = threading.Event()
    function_ran = threading.Event()

    class ObservableExecutionLock:
        def __init__(self): self._lock = threading.RLock()

        def acquire(self): return self._lock.acquire()

        def release(self): self._lock.release()

        def __enter__(self):
            if threading.current_thread().name.startswith("worker_thread_"):
                worker_waiting_for_lock.set()
            self._lock.acquire()
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return self._lock.__exit__(exc_type, exc_value, traceback)

    execution_lock = ObservableExecutionLock()
    monkeypatch.setattr(controller, "_execution_lock", execution_lock)
    execution_lock.acquire()
    try:
        task = controller.asynchronous(lambda: function_ran.set())
        assert worker_waiting_for_lock.wait(timeout = 2)
        task.cancel()
    finally: execution_lock.release()
    assert task.wait(timeout = 2) is True
    assert not function_ran.is_set()

def test_worker_reports_a_task_without_a_function():
    controller = _QueueableController()
    task = Task()
    controller._submit_task(task)
    with pytest.raises(RuntimeError, match = "must have a function"): task.wait(timeout = 2)

def test_worker_captures_base_exceptions_and_marks_tasks_done():
    controller = _QueueableController()

    def raise_keyboard_interrupt(): raise KeyboardInterrupt

    task = controller.asynchronous(raise_keyboard_interrupt)
    with pytest.raises(KeyboardInterrupt): task.wait(timeout = 2)
    assert task.is_done

def test_worker_marks_task_done_after_an_unexpected_task_state_failure():
    class FailingTask(Task):
        @property
        def _cancelled(self): raise RuntimeError("invalid cancellation state")

        @_cancelled.setter
        def _cancelled(self, value): self._state = value

    controller = _QueueableController()
    task = FailingTask()
    controller._submit_task(task)
    with pytest.raises(KillSwitchTriggered): task.wait(timeout = 2)
    assert task.is_done

def test_worker_restarts_for_a_later_async_function():
    controller = _QueueableController()
    worker_threads = []
    first_task = controller.asynchronous(lambda: worker_threads.append(threading.current_thread()))
    assert first_task.wait(timeout = 2) is True
    first_worker = worker_threads[-1]
    first_worker.join(timeout = 2)
    second_task = controller.asynchronous(lambda: worker_threads.append(threading.current_thread()))
    assert second_task.wait(timeout = 2) is True
    second_worker = worker_threads[-1]
    assert first_worker is not second_worker

def test_real_kill_switch_interrupts_a_genuinely_busy_worker_thread(monkeypatch):
    controller = _QueueableController()
    iterations = []

    def busy_function():
        count = 0
        end_time = time.perf_counter() + 5
        while time.perf_counter() < end_time: count += 1
        iterations.append(count)

    task = controller.asynchronous(busy_function)
    main_thread_id = threading.get_ident()
    real_asynchronous_raise = kill_switch_module._asynchronous_raise

    def raise_on_worker_threads(thread_id, exception_type):
        if thread_id != main_thread_id: real_asynchronous_raise(thread_id, exception_type)

    monkeypatch.setattr(kill_switch_module, "_asynchronous_raise", raise_on_worker_threads)
    timer = threading.Timer(0.2, trigger_kill_switch)
    timer.start()
    start_time = time.perf_counter()
    try:
        with pytest.raises(KillSwitchTriggered): task.wait()
        elapsed = time.perf_counter() - start_time
    finally: timer.join(timeout = 2)
    assert elapsed < 1

def test_trigger_kill_switch_reaches_more_than_one_live_worker_thread(monkeypatch):
    def busy_function():
        end_time = time.perf_counter() + 2
        while time.perf_counter() < end_time: pass

    controller_a, controller_b = _QueueableController(), _QueueableController()
    task_a = controller_a.asynchronous(busy_function)
    task_b = controller_b.asynchronous(busy_function)
    main_thread_id = threading.get_ident()
    real_asynchronous_raise = kill_switch_module._asynchronous_raise

    def raise_on_worker_threads(thread_id, exception_type):
        if thread_id != main_thread_id: real_asynchronous_raise(thread_id, exception_type)

    monkeypatch.setattr(kill_switch_module, "_asynchronous_raise", raise_on_worker_threads)
    timer = threading.Timer(0.1, trigger_kill_switch)
    timer.start()
    interrupted = 0
    try:
        for task in (task_a, task_b):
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
    _asynchronous_raise(999999999, KillSwitchTriggered)

@pytest.fixture(autouse = True)
def _reset_kill_switch_event():
    KILL_SWITCH_EVENT.clear()
    yield
    KILL_SWITCH_EVENT.clear()