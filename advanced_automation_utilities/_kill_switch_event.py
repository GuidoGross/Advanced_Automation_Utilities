from .backend.windows.timing._waitable_timer import _WaitableEvent
from .exceptions import KillSwitchTriggered
import ctypes
from threading import Lock, get_ident
import threading
lazy from .task import _ACTIVE_TASKS

KILL_SWITCH_EVENT = _WaitableEvent()
_INTERRUPTIBLE_WAIT_THREADS = set()
_INTERRUPTIBLE_WAIT_LOCK = Lock()

def _register_interruptible_wait():
    with _INTERRUPTIBLE_WAIT_LOCK:
        _INTERRUPTIBLE_WAIT_THREADS.add(get_ident())

def _unregister_interruptible_wait():
    with _INTERRUPTIBLE_WAIT_LOCK:
        _INTERRUPTIBLE_WAIT_THREADS.discard(get_ident())

def _is_thread_in_interruptible_wait(thread_id):
    with _INTERRUPTIBLE_WAIT_LOCK:
        return thread_id in _INTERRUPTIBLE_WAIT_THREADS

def trigger_kill_switch():
    if KILL_SWITCH_EVENT.is_set(): return
    KILL_SWITCH_EVENT.set()
    active_tasks = list(_ACTIVE_TASKS)
    for task in active_tasks: task.cancel()
    active_scheduler_thread_ids = {
        task._thread.ident for task in active_tasks if task._thread is not None and not task.is_done
    }
    current_thread_id = threading.get_ident()
    for thread in threading.enumerate():
        if thread.ident == current_thread_id: continue
        if thread.is_alive() and not _is_thread_in_interruptible_wait(thread.ident) and thread.ident in active_scheduler_thread_ids or thread is threading.main_thread():
            _asynchronous_raise(thread.ident, KillSwitchTriggered)

def _asynchronous_raise(thread_id, exception_type):
    if thread_id is None: return
    result = ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_long(thread_id), ctypes.py_object(exception_type)
    )
    if result == 0: pass
    elif result != 1: ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_long(thread_id), 0)