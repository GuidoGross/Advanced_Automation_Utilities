from ._sound_action import _SoundAction
from .._utilities import _validate_between_range
from ..backend.windows.sound._audio_volume import _set_volume

class _SetVolume(_SoundAction):
    def __init__(self, level, process = None):
        self.level = level
        self.process = process
        _validate_between_range(0, 100, volume_level = self.level)

    def execute(self): _set_volume(self.level, self.process)