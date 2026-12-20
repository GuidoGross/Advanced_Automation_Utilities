from .backend.windows.timing._waitable_timer import _WaitableEvent
from .exceptions import KillSwitchTriggered
lazy from .task import _ACTIVE_TASKS
import threading
import weakref
import ctypes

_KILL_SWITCH_EVENT = _WaitableEvent()
_INTERRUPTIBLE_WAIT_THREADS = set()
_INTERRUPTIBLE_WAIT_LOCK = threading.Lock()
_CALLBACK_THREADS = weakref.WeakSet()
_CALLBACK_THREADS_LOCK = threading.Lock()

def _register_interruptible_wait():
    with _INTERRUPTIBLE_WAIT_LOCK: _INTERRUPTIBLE_WAIT_THREADS.add(threading.get_ident())

def _unregister_interruptible_wait():
    with _INTERRUPTIBLE_WAIT_LOCK: _INTERRUPTIBLE_WAIT_THREADS.discard(threading.get_ident())

def _is_thread_in_interruptible_wait(thread_id):
    with _INTERRUPTIBLE_WAIT_LOCK: return thread_id in _INTERRUPTIBLE_WAIT_THREADS

def _register_callback_thread():
    with _CALLBACK_THREADS_LOCK: _CALLBACK_THREADS.add(threading.current_thread())

def _unregister_callback_thread():
    with _CALLBACK_THREADS_LOCK: _CALLBACK_THREADS.discard(threading.current_thread())

def _trigger_kill_switch():
    if _KILL_SWITCH_EVENT.is_set(): return
    _KILL_SWITCH_EVENT.set()
    for task in list(_ACTIVE_TASKS): task.cancel()
    current_thread = threading.current_thread()
    with _CALLBACK_THREADS_LOCK:
        for thread in list(_CALLBACK_THREADS):
            if (
                thread is not current_thread
                and thread.is_alive()
                and not _is_thread_in_interruptible_wait(thread.ident)
            ): _asynchronous_raise(thread.ident, KillSwitchTriggered)
    main_thread = threading.main_thread()
    if main_thread is not current_thread: _asynchronous_raise(main_thread.ident, KillSwitchTriggered)

def _asynchronous_raise(thread_id, exception_type):
    if thread_id is None: return
    result = ctypes.pythonapi.PyThreadState_SetAsyncExc(
        ctypes.c_long(thread_id), ctypes.py_object(exception_type)
    )
    if result == 0: pass
    elif result != 1: ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_long(thread_id), 0)