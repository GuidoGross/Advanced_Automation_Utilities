from ._sound_action import _SoundAction
from ..backend.windows.sound._audio_volume import _get_volume

class _GetVolume(_SoundAction):
    def __init__(self, process = None):
        self.process = process

    def execute(self): return _get_volume(self.process)