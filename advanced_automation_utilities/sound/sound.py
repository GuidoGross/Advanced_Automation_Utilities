from ._set_volume import _SetVolume
from ._mute import _Mute
from ._unmute import _Unmute
from ._play_beep_sound import _PlayBeepSound
from ._play_system_sound import _PlaySystemSound
from ._play_audio import _PlayAudio
from ._speak import _Speak
from ._volume import _GetVolume
from ._is_muted import _IsMuted
from ..controller import Controller
from ..types import SystemSound
from typing import Optional, Self

class Sound(Controller):
    """
    **`Sound`:** Plays audio, triggers system sounds, synthesizes speech, and controls the volume.

    **Description:**

    Audio playback, text-to-speech, and volume control features. Easily integrate audible alerts using motherboard beeps, play local audio files, trigger native Windows notification sounds, use the built-in Text-To-Speech engine, or set and mute the volume of the whole system or of individual applications, without external dependencies.
    """
    def __init__(self) -> None:
        """
        **Description:**

        Initializes the Sound controller.

        **Returns:**

        **`None`**
        """
        super().__init__()

    def set_volume(self, level: int, process: Optional[str] = None) -> Self:
        """
        **`Sound().set_volume()`:** Sets the volume of the system or of an application.

        **Description:**

        Sets the master volume of the default audio output device, as the Windows volume slider does. With `process`, sets instead the volume of every audio session of the processes with that name (case-insensitively) on every active output device, as the Windows volume mixer does. Raises `AudioSessionNotFoundError` if `process` has no audio session.

        **Arguments:**

        - **`level` (`int`):** Percentage. Must be ≥ 0 and ≤ 100.
        - **`process` (`Optional[str]`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().set_volume(level = 50, process = "spotify.exe")
        ```

        **Note:**

        Windows creates the audio session of an application only when the application starts playing audio, so an application that has not played audio since it started has no volume to set. The volume of an application is relative to the master volume: at 50% with a master volume of 80%, the application plays at 40%.
        """
        return self._execute_action(_SetVolume(level = level, process = process))

    def mute(self, process: Optional[str] = None) -> Self:
        """
        **`Sound().mute()`:** Mutes the system or an application.

        **Description:**

        Mutes the default audio output device. With `process`, mutes instead every audio session of the processes with that name (case-insensitively). The volume level is kept, so `unmute()` restores it. Raises `AudioSessionNotFoundError` if `process` has no audio session.

        **Arguments:**

        - **`process` (`Optional[str]`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().mute(process = "spotify.exe")
        ```
        """
        return self._execute_action(_Mute(process = process))

    def unmute(self, process: Optional[str] = None) -> Self:
        """
        **`Sound().unmute()`:** Unmutes the system or an application.

        **Description:**

        Unmutes the default audio output device. With `process`, unmutes instead every audio session of the processes with that name (case-insensitively). Raises `AudioSessionNotFoundError` if `process` has no audio session.

        **Arguments:**

        - **`process` (`Optional[str]`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().unmute(process = "spotify.exe")
        ```
        """
        return self._execute_action(_Unmute(process = process))

    def play_beep_sound(self, frequency: int, duration: float) -> Self:
        """
        **`Sound().play_beep_sound()`:** Plays a motherboard beep with a specific frequency and duration.

        **Description:**

        Plays a beep sound using the Windows API. Useful for audible notifications.

        **Arguments:**

        - **`frequency` (`int`):** Must be between 37 and 32767.
        - **`duration` (`float`):** Seconds. Must be > 0.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().play_beep_sound(frequency = 1_000, duration = 0.5)
        ```
        """
        return self._execute_action(_PlayBeepSound(frequency = frequency, duration = duration))

    def play_system_sound(self, sound_type: SystemSound) -> Self:
        """
        **`Sound().play_system_sound()`:** Plays a default Windows system sound.

        **Description:**

        Plays a default Windows system sound between the given options.

        **Arguments:**

        - **`sound_type` (`SystemSound`):** Valid options: `"info"`, `"warning"`, `"error"`, `"question"`, `"ok"`. Matching is case-insensitive.

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().play_system_sound(sound_type = "warning")
        ```
        """
        return self._execute_action(_PlaySystemSound(sound_type = sound_type))

    def play_audio(self, file_path: str) -> Self:
        """
        **`Sound().play_audio()`:** Plays an audio file from the file system.

        **Description:**

        Uses the native Windows MCI API for lightweight audio playback.

        **Arguments:**

        - **`file_path` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().play_audio(file_path = "alert.wav")
        ```
        """
        return self._execute_action(_PlayAudio(file_path = file_path))

    def speak(self, text: str) -> Self:
        """
        **`Sound().speak()`:** Synthesizes text to speech using the default Windows voice.

        **Description:**

        Uses native PowerShell SAPI integration for zero-dependency TTS to synthesize text to speech.

        **Arguments:**

        - **`text` (`str`)**

        **Returns:**

        **`Self`**

        **Example:**

        ```python
        Sound().speak(text = "Automation task completed successfully.")
        ```
        """
        return self._execute_action(_Speak(text = text))

    def volume(self, process: Optional[str] = None) -> int:
        """
        **`Sound().volume()`:** Returns the volume of the system or of an application.

        **Description:**

        Returns the master volume of the default audio output device as a percentage. With `process`, returns instead the highest volume among the audio sessions of the processes with that name (case-insensitively), which is the one that is heard. Raises `AudioSessionNotFoundError` if `process` has no audio session.

        **Arguments:**

        - **`process` (`Optional[str]`)**

        **Returns:**

        **`int`**

        **Example:**

        ```python
        application_volume = Sound().volume(process = "spotify.exe")
        ```
        """
        return self._execute_query(_GetVolume(process = process))

    def is_muted(self, process: Optional[str] = None) -> bool:
        """
        **`Sound().is_muted()`:** Checks whether the system or an application is muted.

        **Description:**

        Checks whether the default audio output device is muted. With `process`, returns `True` only if every audio session of the processes with that name (case-insensitively) is muted. Raises `AudioSessionNotFoundError` if `process` has no audio session.

        **Arguments:**

        - **`process` (`Optional[str]`)**

        **Returns:**

        **`bool`**

        **Example:**

        ```python
        is_application_muted = Sound().is_muted(process = "spotify.exe")
        ```
        """
        return self._execute_query(_IsMuted(process = process))