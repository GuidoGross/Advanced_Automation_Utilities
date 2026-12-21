import os
import sys

script_directory = os.path.dirname(os.path.abspath(__file__))
if script_directory in sys.path: sys.path.remove(script_directory)
parent_directory = os.path.dirname(script_directory)
if parent_directory not in sys.path: sys.path.insert(0, parent_directory)

from advanced_automation_utilities import Sound
from tui_utilities import (
    set_window_title, maximize_window, menu, confirm_exit, header, print, wait_for_key
)

AUDIO_PATH = os.path.join(os.environ["WINDIR"], "Media", "tada.wav")

def main():
    set_window_title("Sound Test")
    maximize_window()
    while True:
        selection = menu(
            title = "Sound Test",
            options = {
                "1": "Change the system volume",
                "2": "Change the volume of this script",
                "3": "Play beep sound",
                "4": "Play audio file",
                "5": "Play system sound",
                "6": "Synthesize text to speech",
                "E": "Exit"
            }
        )
        match selection:
            case "1": test_system_volume()
            case "2": test_application_volume()
            case "3": test_play_beep_sound()
            case "4": test_play_audio()
            case "5": test_system_sound()
            case "6": test_speak()
            case "E": confirm_exit()

def test_system_volume():
    sound = Sound()
    header("Change the system volume")
    original_volume = sound.volume()
    was_muted = sound.is_muted()
    print([
        ("Current volume: ", {"bold": True}), (f"{original_volume}%", {"color": "#00bfff"})
    ], alignment = "center")
    print([("\nPlayind audio at ", {}), ("25%", {"color": "#00bfff"}), ("...", {})], alignment = "center")
    sound.unmute().set_volume(25).play_audio(AUDIO_PATH)
    print("\nPlaying audio while muted...", alignment = "center")
    sound.mute().play_audio(AUDIO_PATH)
    print("\nRestoring the original volume...", alignment = "center")
    sound.set_volume(original_volume)
    if not was_muted: sound.unmute()
    wait_for_key()

def test_application_volume():
    sound = Sound()
    process = os.path.basename(sys.executable)
    header("Change the volume of this script")
    print([
        ("This affects every process named ", {}), (f"{process}", {"color": "#00bfff"}), (".", {})
    ], alignment = "center")
    print("\nPlaying audio at the current volume...", alignment = "center")
    sound.play_audio(AUDIO_PATH)
    original_volume = sound.volume(process)
    print([("\nPlaying audio at ", {}), ("25%", {"color": "#00bfff"}), ("...", {})], alignment = "center")
    sound.set_volume(25, process = process).play_audio(AUDIO_PATH)
    print("\nRestoring the original volume...", alignment = "center")
    sound.set_volume(original_volume, process = process)
    wait_for_key()

def test_play_beep_sound():
    sound = Sound()
    header("Play beep sound")
    print("Playing beep sound...", alignment = "center")
    sound.play_beep_sound(1_000, 0.5)

def test_play_audio():
    sound = Sound()
    header("Play audio file")
    print("Playing audio file...", alignment = "center")
    sound.play_audio(AUDIO_PATH)

def test_system_sound():
    sound = Sound()
    header("Play system sound")
    print("Playing system sound...", alignment = "center")
    sound.play_system_sound("warning")

def test_speak():
    sound = Sound()
    header("Synthesize text to speech")
    print("Playing message...", alignment = "center")
    sound.speak("Hello, world!")

if __name__ == "__main__": main()