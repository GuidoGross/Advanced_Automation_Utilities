from ._scheduler_action import _SchedulerAction

class _Resume(_SchedulerAction):
    def execute(self):
        for task in self._copy_tasks(self.tasks, self.tasks_lock): task.resume()