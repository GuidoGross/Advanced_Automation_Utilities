from ._sound_action import _SoundAction
from ..backend.windows.sound._audio_volume import _is_muted

class _IsMuted(_SoundAction):
    def __init__(self, process = None):
        self.process = process

    def execute(self): return _is_muted(self.process)