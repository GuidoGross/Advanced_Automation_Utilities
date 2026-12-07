from abc import ABC, abstractmethod

class _ProcessAction(ABC):
    @abstractmethod
    def execute(self):
        pass