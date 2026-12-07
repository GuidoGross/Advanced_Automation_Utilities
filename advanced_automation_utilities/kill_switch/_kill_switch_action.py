from abc import ABC, abstractmethod

class _KillSwitchAction(ABC):
    @abstractmethod
    def execute(self):
        pass