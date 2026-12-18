from .mouse import Mouse, MousePhysics
from .keyboard import Keyboard, KeyboardPhysics
from .screen import Screen
from .timing import Timing, measure_time
from .sound import Sound
from .clipboard import Clipboard
from .process import Process
from .file import File
from .window import Window
from .power import Power
from .scheduler import Scheduler
from .kill_switch import KillSwitch
from .lock import lock

KillSwitch().activate()

__all__ = [
    "Mouse", "MousePhysics",
    "Keyboard", "KeyboardPhysics",
    "Screen",
    "Timing", "measure_time",
    "Sound",
    "Clipboard",
    "Process",
    "File",
    "Window",
    "Power",
    "Scheduler",
    "KillSwitch",
    "lock"
]