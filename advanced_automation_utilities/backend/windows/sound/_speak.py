from .._windows_backend_utilities import _ensure_windows

_ensure_windows()

lazy import base64
lazy import subprocess

def _speak(text):
    command = f"$ErrorActionPreference = 'Stop'; Add-Type -AssemblyName System.Speech; $text = [Text.Encoding]::Unicode.GetString([Convert]::FromBase64String('{_encode(text)}')); (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak($text)"
    result = subprocess.run(
        ["powershell", "-NoProfile", "-EncodedCommand", _encode(command)],
        creationflags = subprocess.CREATE_NO_WINDOW,
        capture_output = True
    )
    if result.returncode: raise RuntimeError("Windows could not synthesize the text.")

def _encode(text): return base64.b64encode(text.encode("utf-16-le")).decode("ascii")