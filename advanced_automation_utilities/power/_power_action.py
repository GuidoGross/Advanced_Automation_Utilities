from abc import ABC, abstractmethod

class _PowerAction(ABC):
    @abstractmethod
    def execute(self):
        pass