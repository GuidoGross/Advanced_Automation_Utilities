from abc import ABC, abstractmethod
import threading

class _SchedulerAction(ABC):
    def __init__(self, tasks = None, tasks_lock = None):
        self.tasks = tasks
        self.tasks_lock = tasks_lock

    @abstractmethod
    def execute(self):
        pass

    @staticmethod
    def _copy_tasks(tasks, tasks_lock):
        with tasks_lock: return list(tasks)

    @staticmethod
    def _start_task(task, target, arguments, tasks, tasks_lock):
        thread = threading.Thread(
            target = target, args = arguments, daemon = True, name = f"scheduler_thread_{id(task)}"
        )
        with tasks_lock:
            task._attach_thread(thread)
            tasks.add(task)
        thread.start()
        return task

    @staticmethod
    def _finish_task(task, tasks, tasks_lock):
        task._done_event.set()
        with tasks_lock: tasks.discard(task)