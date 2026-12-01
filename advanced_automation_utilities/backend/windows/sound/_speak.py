from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import base64
lazy import subprocess

def _speak(text):
    safe_text = text.replace("'", "''")
    command = f"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('{safe_text}')"
    encoded_command = base64.b64encode(command.encode("utf-16-le")).decode("utf-8")
    subprocess.run(
        ["powershell", "-EncodedCommand", encoded_command], creationflags = subprocess.CREATE_NO_WINDOW
    )