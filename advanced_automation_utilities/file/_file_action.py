from abc import ABC, abstractmethod

class _FileAction(ABC):
    @abstractmethod
    def execute(self):
        pass