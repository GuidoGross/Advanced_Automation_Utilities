import threading

class _ClassReadWriteLock:
    def __init__(self):
        self._condition = threading.Condition()
        self._shared_owners = {}
        self._exclusive_owner = None
        self._exclusive_depth = 0
        self._waiting_exclusive = 0

    def acquire_shared(self):
        thread_id = threading.get_ident()
        with self._condition:
            if self._exclusive_owner == thread_id or thread_id in self._shared_owners:
                self._shared_owners[thread_id] = self._shared_owners.get(thread_id, 0) + 1
                return
            while self._exclusive_owner is not None or self._waiting_exclusive > 0: self._condition.wait()
            self._shared_owners[thread_id] = 1

    def release_shared(self):
        thread_id = threading.get_ident()
        with self._condition:
            depth = self._shared_owners.get(thread_id, 0)
            if depth <= 1:
                self._shared_owners.pop(thread_id, None)
                self._condition.notify_all()
            else: self._shared_owners[thread_id] = depth - 1

    def acquire_exclusive(self):
        thread_id = threading.get_ident()
        with self._condition:
            if self._exclusive_owner == thread_id:
                self._exclusive_depth += 1
                return
            if thread_id in self._shared_owners:
                raise RuntimeError(
                    "Cannot acquire a class-wide lock while holding an instance lock on the same controller."
                )
            self._waiting_exclusive += 1
            try:
                while self._exclusive_owner is not None or bool(self._shared_owners):
                    self._condition.wait()
                self._exclusive_owner = thread_id
                self._exclusive_depth = 1
            finally: self._waiting_exclusive -= 1

    def release_exclusive(self):
        with self._condition:
            self._exclusive_depth -= 1
            if self._exclusive_depth <= 0:
                self._exclusive_owner = None
                self._exclusive_depth = 0
                self._condition.notify_all()