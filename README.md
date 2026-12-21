<div align = "center">

# **Advanced Automation Utilities**

[![Version](https://img.shields.io/pypi/v/advanced_automation_utilities?color=blue&labelColor=grey&label=Version&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA0NDggNTEyIj48cGF0aCBmaWxsPSJ3aGl0ZSIgZD0iTTAgODBWMjI5LjVjMCAxNyA2LjcgMzMuMyAxOC43IDQ1LjNsMTc2IDE3NmMyNSAyNSA2NS41IDI1IDkwLjUgMEw0MTguNyAzMTcuM2MyNS0yNSAyNS02NS41IDAtOTAuNWwtMTc2LTE3NmMtMTItMTItMjguMy0xOC43LTQ1LjMtMTguN0g0OEMyMS41IDMyIDAgNTMuNSAwIDgwem0xMTIgMzJhMzIgMzIgMCAxIDEgMCA2NCAzMiAzMiAwIDEgMSAwLTY0eiIvPjwvc3ZnPg==&logoColor=white&style=flat-square)](https://pypi.org/project/advanced_automation_utilities/)
[![Python version](https://img.shields.io/badge/Python_version-%E2%89%A5_v3.15-blue?labelColor=grey&logo=python&logoColor=white&style=flat-square)](https://www.python.org/downloads/)
[![Windows version](https://img.shields.io/badge/Windows_version-%E2%89%A5_10-blue?labelColor=grey&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA4OCA4OCI+PHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0wIDEyLjQgTDM1LjcgNy42IFY0MS42IEgwIFogTTM5LjYgNyBMODggMCBWNDEuNiBIMzkuNiBaIE0wIDQ2LjQgSDM1LjcgVjgwLjQgTDAgNzUuNiBaIE0zOS42IDQ2LjQgSDg4IFY4OCBMMzkuNiA4MSBaIi8+PC9zdmc+&logoColor=white&style=flat-square)](https://www.microsoft.com/software-download/windows10)
[![Total downloads](https://img.shields.io/pepy/dt/advanced_automation_utilities?color=blue&labelColor=grey&label=Total%20downloads&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA1MTIgNTEyIj48cGF0aCBmaWxsPSJ3aGl0ZSIgZD0iTTI4OCAzMmMwLTE3LjctMTQuMy0zMi0zMi0zMnMtMzIgMTQuMy0zMiAzMmwwIDI0Mi43LTczLjQtNzMuNGMtMTIuNS0xMi41LTMyLjgtMTIuNS00NS4zIDBzLTEyLjUgMzIuOCAwIDQ1LjNsMTI4IDEyOGMxMi41IDEyLjUgMzIuOCAxMi41IDQ1LjMgMGwxMjgtMTI4YzEyLjUtMTIuNSAxMi41LTMyLjggMC00NS4zcy0zMi44LTEyLjUtNDUuMyAwTDI4OCAyNzQuNyAyODggMzJ6TTY0IDM1MmMtMzUuMyAwLTY0IDI4LjctNjQgNjRsMCAzMmMwIDM1LjMgMjguNyA2NCA2NCA2NGwzODQgMGMzNS4zIDAgNjQtMjguNyA2NC02NGwwLTMyYzAtMzUuMy0yOC43LTY0LTY0LTY0bC0xMDEuNSAwLTQ1LjMgNDUuM2MtMjUgMjUtNjUuNSAyNS05MC41IDBMMTY1LjUgMzUyIDY0IDM1MnptMzY4IDU2YTI0IDI0IDAgMSAxIDAgNDggMjQgMjQgMCAxIDEgMC00OHoiLz48L3N2Zz4=&logoColor=white&style=flat-square)](https://pepy.tech/project/advanced_automation_utilities)
[![Sponsor](https://img.shields.io/badge/Sponsor-Ko--fi-blue?labelColor=grey&logo=ko-fi&logoColor=white&style=flat-square)](https://ko-fi.com/guidoivangross)

**A powerful, native Python library for Windows automation, featuring scheduled asynchronous execution, advanced human-like physics, fast screen vision, an emergency kill switch and zero dependence on heavy automation libraries. It leverages native `ctypes` hooks for maximum speed, security, and lower overhead.**

</div>

## **Purpose**

**This library is designed for scripts and applications that need:**

- Reliable, human-like mouse movements and typing natively in Windows, with configurable physics and simulated typing errors.
- Low-level keyboard hooks to read the state of keys and shortcuts and to block physical input.
- Fast and accurate screen vision: OCR, image matching, screenshots and pixel colors.
- Scheduled asynchronous tasks that can be paused, resumed and cancelled, method chaining and controller locking.
- An emergency kill switch that stops the automation at any moment.
- Control of the system: windows, processes and their priority, files and folders, the clipboard, sound and volume, and the session and power state.
- Precise, interruptible timing.

## **Requirements**

### **Dependencies**

- `mss` (v10.2.0 or higher)
- `numpy` (v2.2.0 or higher)
- `opencv-python` (v4.10.0 or higher)
- `pillow` (v12.3.0 or higher)
- `psutil` (v6.0.0 or higher)
- `tui_utilities` (v1.9.17 or higher)
- `winrt-Windows.Foundation` (v3.2.0 or higher)
- `winrt-Windows.Foundation.Collections` (v3.2.0 or higher)
- `winrt-Windows.Graphics.Imaging` (v3.2.0 or higher)
- `winrt-Windows.Media.Ocr` (v3.2.0 or higher)
- `winrt-Windows.Storage.Streams` (v3.2.0 or higher)

### **Optional dependencies**

- `hypothesis` (v6.47.4 or higher)
- `pre-commit` (v3.2.0 or higher)
- `pytest` (v7.2.0 or higher)
- `pytest-cov` (v6.0.0 or higher)

> [!NOTE]
> Standard library modules are used where possible; only external dependencies are listed.

### **Setuptools version**

Setuptools 77.0 or higher

### **Python version**

Python 3.15 or higher

### **Operating System**

Windows 10 or higher.

## **Installation**

- **Install:**

    ```powershell
    pip install advanced_automation_utilities
    ```

- **Show:**

    ```powershell
    pip show advanced_automation_utilities
    ```

- **Update:**

    ```powershell
    pip install -U advanced_automation_utilities
    ```

- **Uninstall:**

    ```powershell
    pip uninstall -y advanced_automation_utilities
    ```

## **Import**

```python
from advanced_automation_utilities import (
    Mouse, MousePhysics,
    Keyboard, KeyboardPhysics,
    Screen,
    Timing, measure_time,
    Sound,
    Clipboard,
    Process,
    File,
    Window,
    Power,
    Scheduler,
    KillSwitch,
    lock
)
from advanced_automation_utilities.presets import (
    MOUSE_NORMAL, MOUSE_SLOW, MOUSE_FAST,
    KEYBOARD_NORMAL, KEYBOARD_SLOW, KEYBOARD_FAST
)
from advanced_automation_utilities.exceptions import (
    WindowNotFoundError, AudioSessionNotFoundError, KillSwitchTriggered
)
from advanced_automation_utilities.types import (
    Controller,
    Task,
    MouseButton,
    KeyName,
    ScrollDirection,
    ColorFormat,
    PixelColor,
    SystemSound,
    ProcessPriority,
    IntervalMode
)
```

## **Features**

The full documentation, API references, and examples are in the **[GitHub Wiki](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki)**.

**Choose a section to explore:**

- **[Mouse](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Mouse)**: movement, clicks, drag and drop, scrolling, wandering, pointer position and color, and physics.
- **[Keyboard](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Keyboard)**: typing with simulated errors, hotkeys, key and shortcut state, key blocking and physics.
- **[Screen](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Screen)**: screenshots, OCR text reading and location, image location, pixel colors, resolution and work area.
- **[Timing](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Timing)**: exact, random and conditional waits, current time and performance measuring.
- **[Sound](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Sound)**: system or application volume and muting, beeps, system sounds, audio files and TTS.
- **[Clipboard](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Clipboard)**: read and write clipboard text, images, files and custom formats, and save and restore its whole content.
- **[Process](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Process)**: start, terminate, prioritize and inspect processes.
- **[File](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/File)**: open, create, delete, copy and move files or folders.
- **[Window](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Window)**: activate, move, resize, minimize, maximize, restore and close windows, and read the active window title.
- **[Power](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Power)**: lock the screen, sign out, sleep, hibernate, shut down and restart.
- **[Scheduler](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Scheduler)**: scheduled non-blocking executions, task control, and controller locking.
- **[Types](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Types)**: public runtime classes and type aliases used across the API.
- **[KillSwitch](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/KillSwitch)**: interrupt automation with an emergency shortcut active by default.
- **[Physics](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Physics)**: configurable human-like mouse and keyboard behaviors and their presets.
- **[Exceptions](https://github.com/GuidoGross/Advanced_Automation_Utilities/wiki/Exceptions)**: library-specific errors.

## **Support**

If you found this library helpful in your projects, consider buying me a coffee! It helps support the ongoing development, maintenance, and the creation of more open-source tools.

[![Sponsor](https://img.shields.io/badge/Sponsor-Ko--fi-blue?labelColor=grey&logo=ko-fi&logoColor=white&style=for-the-badge)](https://ko-fi.com/guidoivangross)