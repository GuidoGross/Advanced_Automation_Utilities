from abc import ABC, abstractmethod

class _ClipboardAction(ABC):
    @abstractmethod
    def execute(self):
        pass