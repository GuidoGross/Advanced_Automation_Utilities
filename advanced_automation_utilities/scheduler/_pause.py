from ._scheduler_action import _SchedulerAction

class _Pause(_SchedulerAction):
    def execute(self):
        for task in self._copy_tasks(self.tasks, self.tasks_lock): task.pause()