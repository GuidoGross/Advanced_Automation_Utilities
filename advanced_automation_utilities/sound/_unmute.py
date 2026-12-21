from ._sound_action import _SoundAction
from ..backend.windows.sound._audio_volume import _set_mute

class _Unmute(_SoundAction):
    def __init__(self, process = None):
        self.process = process

    def execute(self): _set_mute(False, self.process)