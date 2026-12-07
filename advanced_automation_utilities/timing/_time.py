from ._timing_action import _TimingAction
import time

class _GetTime(_TimingAction):
    def execute(self): return time.perf_counter()